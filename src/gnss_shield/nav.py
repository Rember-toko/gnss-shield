"""WGS84 transforms, checked WLS and a planar inertial error-state EKF."""
import numpy as np
from .contracts import finite_array


def lla_to_ecef(lat, lon, height):
    lat, lon = np.deg2rad([lat, lon])
    e2 = 6.69437999014e-3
    n = 6378137. / np.sqrt(1 - e2 * np.sin(lat)**2)
    return np.array([(n+height)*np.cos(lat)*np.cos(lon),
                     (n+height)*np.cos(lat)*np.sin(lon), (n*(1-e2)+height)*np.sin(lat)])


def ecef_to_lla(xyz):
    x, y, z = finite_array(xyz, (3,), 'ECEF')
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1-6.69437999014e-3))
    for _ in range(12):
        n = 6378137. / np.sqrt(1-6.69437999014e-3*np.sin(lat)**2)
        lat = np.arctan2(z + 6.69437999014e-3*n*np.sin(lat), p)
    h = p*np.cos(lat) + z*np.sin(lat) - 6378137.*np.sqrt(1-6.69437999014e-3*np.sin(lat)**2)
    return np.array([np.rad2deg(lat), np.rad2deg(np.arctan2(y, x)), h])


def enu_rotation(origin):
    a, b = np.deg2rad(origin[:2])
    return np.array([[-np.sin(b), np.cos(b), 0],
                     [-np.sin(a)*np.cos(b), -np.sin(a)*np.sin(b), np.cos(a)],
                     [np.cos(a)*np.cos(b), np.cos(a)*np.sin(b), np.sin(a)]])


def wls(sat, rho, sigma, initial):
    good = np.isfinite(rho) & np.isfinite(sigma) & (sigma > 0)
    sat, rho, sigma = sat[good], rho[good], sigma[good]
    if len(rho) < 4:
        raise ValueError('insufficient satellites')
    state = np.r_[initial, 0.].astype(float)
    converged = False
    for _ in range(20):
        d = state[:3] - sat
        r = np.linalg.norm(d, axis=1)
        h = np.c_[d/r[:, None], np.ones(len(r))]
        a = h / sigma[:, None]
        if np.linalg.matrix_rank(a) < 4 or np.linalg.cond(a) > 1e6:
            raise ValueError('rank deficient or ill-conditioned geometry')
        delta = np.linalg.lstsq(a, (rho-r-state[3])/sigma, rcond=None)[0]
        state += delta
        if np.linalg.norm(delta) < 1e-5:
            converged = True
            break
    if not converged:
        raise ValueError('WLS did not converge')
    d = state[:3] - sat
    r = np.linalg.norm(d, axis=1)
    h = np.c_[d/r[:, None], np.ones(len(r))]
    cov = np.linalg.inv((h/sigma[:, None]).T @ (h/sigma[:, None]))
    residual = rho-r-state[3]
    return state, cov, residual, float(np.sum((residual/sigma)**2)), len(rho)-4


def exclude_fault(sat, rho, sigma, initial, threshold):
    """Bounded single-satellite exclusion; cannot identify coherent faults."""
    full = wls(sat, rho, sigma, initial)
    if full[4] <= 0 or full[3] <= threshold(full[4]):
        return full, None
    candidates = []
    for j in np.flatnonzero(np.isfinite(rho)):
        r = rho.copy(); r[j] = np.nan
        try:
            solution = wls(sat, r, sigma, initial)
            if solution[4] > 0 and solution[3] <= threshold(solution[4]):
                candidates.append((solution[3]/solution[4], solution, int(j)))
        except ValueError:
            continue
    if not candidates:
        return full, None
    _, solution, j = min(candidates, key=lambda x: x[0])
    return solution, j


class InertialFilter:
    """State [east,north,v_e,v_n,yaw,b_ax,b_ay]; level-plane approximation."""
    def __init__(self, position, covariance):
        self.x = np.r_[position, 0., 0., 0., 0., 0.]
        self.p = np.diag([25., 25., 25., 25., .03, .01, .01])
        self.p[:2, :2] = covariance

    def predict(self, dt, accel, gyro):
        if not 0 < dt <= 10:
            raise ValueError('prediction interval outside supported range')
        valid = np.isfinite(accel).all() and np.isfinite(gyro)
        if not valid:
            accel, gyro = np.zeros(2), 0.
        yaw = self.x[4] + gyro*dt
        c, s = np.cos(yaw), np.sin(yaw)
        rot = np.array([[c, -s], [s, c]])
        u = accel-self.x[5:7]
        a = rot @ u
        dy = np.array([[-s, -c], [c, -s]]) @ u
        f = np.eye(7)
        f[:2, 2:4] = np.eye(2)*dt
        f[:2, 4] = dy*dt**2/2; f[2:4, 4] = dy*dt
        f[:2, 5:7] = -rot*dt**2/2; f[2:4, 5:7] = -rot*dt
        self.x[:2] += self.x[2:4]*dt + a*dt**2/2
        self.x[2:4] += a*dt
        self.x[4] = yaw
        g = np.zeros((7, 2)); g[:2] = np.eye(2)*dt**2/2; g[2:4] = np.eye(2)*dt
        q = g @ g.T * (.15 if valid else 3.)**2
        q[4, 4] += (.003*dt)**2
        q[5:7, 5:7] += np.eye(2)*1e-6*dt
        self.p = f @ self.p @ f.T + q
        return valid

    def innovation(self, position, covariance):
        v = position - self.x[:2]
        s = self.p[:2, :2] + covariance
        return v, float(v @ np.linalg.solve(s, v))

    def update(self, position, covariance):
        h = np.zeros((2, 7)); h[:, :2] = np.eye(2)
        s = h @ self.p @ h.T + covariance
        k = np.linalg.solve(s, h @ self.p).T
        self.x += k @ (position-self.x[:2])
        a = np.eye(7)-k @ h
        self.p = a @ self.p @ a.T + k @ covariance @ k.T
        self.p = (self.p + self.p.T)/2
