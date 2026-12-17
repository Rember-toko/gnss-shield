"""Vetted AES-GCM, authenticated headers and explicit anti-replay state.

Seed-derived credentials are public demonstration credentials for isolated virtual
worlds. Never use them for a real link. A new run reconstructs the same world;
live transmitter counters and receiver state must be restored together.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import struct
import zlib
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HEADER = struct.Struct('>4sBHHIQH')
MAGIC = b'SSH1'
MAX_FRAME = 384
DESTINATION = 7


def demo_key(context, station, session=1, purpose='command'):
    return hmac.digest(hashlib.sha256(('public-demo-world:' + context).encode()).digest(),
                       f'{purpose}:{station}:{session}'.encode(), 'sha256')


@dataclass(frozen=True)
class Frame:
    header: bytes
    station: int
    session: int
    sequence: int
    ciphertext: bytes


def parse(raw):
    if not isinstance(raw, bytes) or not HEADER.size + 20 <= len(raw) <= MAX_FRAME:
        raise ValueError('FRAME_LENGTH')
    magic, version, destination, station, session, seq, size = HEADER.unpack(raw[:HEADER.size])
    if magic != MAGIC or version != 1 or destination != DESTINATION:
        raise ValueError('FRAME_ADDRESS_OR_VERSION')
    if size != len(raw) - HEADER.size - 4:
        raise ValueError('FRAME_LENGTH')
    if zlib.crc32(raw[:-4]) != int.from_bytes(raw[-4:], 'big'):
        raise ValueError('CRC_FAILED')
    return Frame(raw[:HEADER.size], station, session, seq, raw[HEADER.size:-4])


def crc_frame(raw_without_crc):
    return raw_without_crc + zlib.crc32(raw_without_crc).to_bytes(4, 'big')


class Transmitter:
    def __init__(self, context, station=1, session=1, next_sequence=1):
        if not 1 <= session < 2**32 or not 1 <= next_sequence < 2**64:
            raise ValueError('Invalid session/sequence')
        self.context, self.station, self.session = context, station, session
        self.next_sequence = next_sequence

    def send(self, command, argument=1):
        if self.next_sequence >= 2**64:
            raise ValueError('Sequence exhausted; rotate session')
        seq = self.next_sequence
        payload = json.dumps({'command': command, 'argument': argument},
                             sort_keys=True, separators=(',', ':')).encode()
        header = HEADER.pack(MAGIC, 1, DESTINATION, self.station, self.session, seq, len(payload) + 16)
        nonce = struct.pack('>IQ', self.session, seq)
        ct = AESGCM(demo_key(self.context, self.station, self.session)).encrypt(nonce, payload, header)
        raw = crc_frame(header + ct)
        if len(raw) > MAX_FRAME:
            raise ValueError('Payload too long')
        self.next_sequence += 1
        return raw

    def snapshot(self):
        return dict(station=self.station, session=self.session, next_sequence=self.next_sequence)


class Receiver:
    def __init__(self, context, snapshot=None):
        self.context = context
        self.sessions = {1: 1, 2: 1}
        self.replay = {}
        self.state = dict(mode='SAFE', payload_power=False, telemetry_rate=1)
        self.last_execution = {1: -1e9, 2: -1e9}
        self.executed = 0
        if snapshot:
            self.sessions = {int(k): int(v) for k, v in snapshot['sessions'].items()}
            self.replay = {k: (int(v[0]), int(v[1])) for k, v in snapshot['replay'].items()}
            self.state = dict(snapshot['state'])
            self.last_execution = {int(k): float(v) for k, v in snapshot['last_execution'].items()}
            self.executed = snapshot['executed']

    def process(self, raw, now_s):
        result = dict(verdict='', authenticated=False, executed=False, state=dict(self.state))
        try:
            frame = parse(raw)
        except ValueError as exc:
            return result | dict(verdict=str(exc))
        if self.sessions.get(frame.station) != frame.session:
            return result | dict(verdict='UNKNOWN_SECURITY_CONTEXT')
        key = f'{frame.station}:{frame.session}'
        try:
            payload = AESGCM(demo_key(self.context, frame.station, frame.session)).decrypt(
                struct.pack('>IQ', frame.session, frame.sequence), frame.ciphertext, frame.header)
        except InvalidTag:
            return result | dict(verdict='AUTH_FAILED')
        result['authenticated'] = True
        highest, bitmap = self.replay.get(key, (0, 0))
        offset = highest - frame.sequence
        if frame.sequence == 0 or (offset >= 0 and (offset >= 64 or bitmap & (1 << offset))):
            return result | dict(verdict='REPLAY_REJECTED')
        # Authenticated messages consume freshness even if their command is denied.
        if frame.sequence > highest:
            shift = frame.sequence - highest
            bitmap = ((bitmap << shift) | 1) & ((1 << 64) - 1) if shift < 64 else 1
            highest = frame.sequence
        else:
            bitmap |= 1 << offset
        self.replay[key] = (highest, bitmap)
        try:
            body = json.loads(payload)
            command, argument = body['command'], body['argument']
            if not isinstance(argument, int) or isinstance(argument, bool):
                raise ValueError('ARGUMENT_INVALID')
        except (ValueError, TypeError, KeyError):
            return result | dict(verdict='PAYLOAD_INVALID')
        if now_s - self.last_execution[frame.station] < .2:
            return result | dict(verdict='AUTHENTICATED_RATE_LIMIT')
        if command not in ('PING', 'REQUEST_STATUS') and frame.station != 1:
            return result | dict(verdict='PERMISSION_DENIED')
        if command == 'SET_MODE':
            if argument not in (0, 1):
                return result | dict(verdict='ARGUMENT_INVALID')
            self.state['mode'] = 'OPERATING' if argument else 'SAFE'
            if argument == 0:
                self.state['payload_power'] = False
        elif command == 'SET_PAYLOAD_POWER':
            if argument not in (0, 1):
                return result | dict(verdict='ARGUMENT_INVALID')
            if argument and self.state['mode'] != 'OPERATING':
                return result | dict(verdict='INTERLOCK_BLOCKED')
            self.state['payload_power'] = bool(argument)
        elif command == 'SET_TELEMETRY_RATE':
            if not 1 <= argument <= 10:
                return result | dict(verdict='ARGUMENT_INVALID')
            self.state['telemetry_rate'] = argument
        elif command not in ('PING', 'REQUEST_STATUS'):
            return result | dict(verdict='UNKNOWN_COMMAND')
        self.executed += 1
        self.last_execution[frame.station] = now_s
        ack = json.dumps(dict(station=frame.station, session=frame.session,
                              sequence=frame.sequence, verdict='COMMAND_EXECUTED'), sort_keys=True).encode()
        tag = hmac.digest(demo_key(self.context, frame.station, frame.session, 'ack'), ack, 'sha256')
        return result | dict(verdict='COMMAND_EXECUTED', executed=True, state=dict(self.state),
                             ack=ack.hex(), ack_tag=tag.hex(), sequence=frame.sequence)

    def rotate(self, station, new_session, authorization):
        """Rotation must be authorized out of band by an authenticated root context."""
        message = f'rotate:{station}:{new_session}'.encode()
        expected = hmac.digest(demo_key(self.context, station, self.sessions[station], 'management'), message, 'sha256')
        if new_session <= self.sessions[station] or not hmac.compare_digest(expected, authorization):
            raise ValueError('SESSION_ROTATION_DENIED')
        self.sessions[station] = new_session
        # No old replay state or active-key contexts grow without bound.
        self.replay = {k: v for k, v in self.replay.items() if not k.startswith(f'{station}:')}

    def snapshot(self):
        return dict(sessions=self.sessions, replay=self.replay, state=self.state,
                    last_execution=self.last_execution, executed=self.executed)


def verify_ack(context, station, session, sequence, ack_hex, tag_hex):
    try:
        ack, tag = bytes.fromhex(ack_hex), bytes.fromhex(tag_hex)
        valid = hmac.compare_digest(hmac.digest(demo_key(context, station, session, 'ack'), ack, 'sha256'), tag)
        body = json.loads(ack)
        return valid and body == dict(station=station, session=session, sequence=sequence, verdict='COMMAND_EXECUTED')
    except (ValueError, TypeError):
        return False
