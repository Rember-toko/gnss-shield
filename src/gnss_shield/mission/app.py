"""Guided navigation-integrity demonstration, running entirely on loopback."""
import json
import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from gnss_shield.app import model, recorded_view, signal_view, readable_reason
from gnss_shield.mission.model import Clock, PRESETS, build, received, receiver_xyz, replay_settings
from gnss_shield.mission.views import BLUE, TEAL, AMBER, network, topology
from gnss_shield.uplink.app import workspace as uplink

STYLE = """<style>
.stApp {background:#0c1520;color:#e5edf3}
section[data-testid="stSidebar"] {background:#111f2c;border-right:1px solid #293a49}
.block-container {max-width:1330px;padding-top:3.4rem}
h1,h2,h3 {letter-spacing:-.035em}
h1 {font-size:2.25rem!important}
div[data-testid="stMetricValue"] {font-size:1.55rem;font-variant-numeric:tabular-nums}
div[data-testid="stMetric"] {border-top:1px solid #385366;padding-top:.45rem}
header[data-testid="stHeader"] {background:#0c1520}
[data-testid="stDecoration"] {display:none}
button[data-testid^="stBaseButton-primary"] {background:#60dfcd!important;border-color:#60dfcd!important}
button[data-testid^="stBaseButton-primary"] * {color:#10212a!important}
button:focus-visible {outline:2px solid #60dfcd}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}
</style>"""


@st.cache_data(max_entries=5,show_spinner="Preparing receiver measurements and decisions…")
def load(preset,seed):
    return build(preset,seed,model())


@st.cache_data(max_entries=2,show_spinner=False)
def archive(preset,seed):
    return load(preset,seed).export()


def fmt(value):
    return f'{value:.2f}' if pd.notna(value) else 'Unavailable'


def matrix(row, age):
    checks=[]
    for title,field,limit in [('Range residual','residual_statistic','residual_limit'),
                               ('Motion innovation (NIS)','nis','nis_limit'),
                               ('Signal anomaly score','ml_score','ml_limit')]:
        value, bound = row.get(field),row.get(limit)
        result='Unavailable' if pd.isna(value) or pd.isna(bound) else ('Above limit' if value>bound else 'Within limit')
        checks.append((title,fmt(value),fmt(bound),result))
    checks.extend([
        ('Range observability',str(int(row.range_count)),'4+ for WLS','Available' if row.gnss_available else 'Unavailable'),
        ('Independent IMU','Present' if row.imu_available else 'Missing','Finite acceleration and yaw rate','Available' if row.imu_available else 'Unavailable'),
        ('Position service',fmt(row.get('position_sigma_m'))+' m','σ ≤ 50 m, coast ≤ 30 s, valid covariance','Usable' if row.position_usable else 'Unavailable'),
        ('Backend freshness',f'{age} s','Report every second','Stale' if age else 'Current')])
    return pd.DataFrame(checks,columns=['Evidence','Value','Reference','Result'])


def history(mission,node,epoch,view):
    table=mission.receivers[node].iloc[:epoch+1]
    fig=go.Figure()
    for key,name,color,dash in [('gnss','GNSS',AMBER,'dot'),('fusion','Ordinary fusion',BLUE,'dash'),('shield','Shield',TEAL,'solid')]:
        if view=='Error against truth':
            x,y=table.sequence,mission.evaluation[node].iloc[:epoch+1][key+'_error_m']
        else:
            x,y=table[key+'_e_m'].where(table.delivered),table[key+'_n_m'].where(table.delivered)
        fig.add_scatter(x=x,y=y,name=name,mode='lines+markers' if len(x)==1 else 'lines',
                        line=dict(color=color,dash=dash),connectgaps=False)
    track=view!='Error against truth'
    fig.update_layout(height=285,margin=dict(l=0,r=10,t=4,b=0),legend=dict(orientation='h'),
        xaxis_title='East (m)' if track else 'Mission time (s)',yaxis_title='North (m)' if track else 'Horizontal error (m)')
    if track: fig.update_yaxes(scaleanchor='x',scaleratio=1)
    return fig


def incident(mission,node,epoch):
    table=mission.receivers[node].iloc[:epoch+1]
    events=table.loc[table.delivered,['sequence','status','action','evidence']].copy()
    events=events[(events.status!=events.status.shift()) | (events.action!=events.action.shift())]
    link=table[table.delivered!=table.delivered.shift()].iloc[1:]
    for row in link.itertuples():
        events.loc[len(table)+row.sequence]=[row.sequence,'Telemetry','Restored' if row.delivered else 'Isolated','Station delivery model']
    st.dataframe(events.sort_values('sequence',ascending=False).head(12),hide_index=True,use_container_width=True)


def evaluate(mission,node,epoch):
    truth=mission.evaluation[node].iloc[:epoch+1]
    log=mission.receivers[node].iloc[:epoch+1]
    st.caption('Instructor view · synthetic reference and onboard log through the selected epoch, including isolated periods.')
    st.plotly_chart(history(mission,node,epoch,'Error against truth'),use_container_width=True)
    flag, label=log.anomaly_flag,truth.fault
    onset=truth.index[label]
    hits=truth.index[label & flag]
    delay=f'{hits[0]-onset[0]} s' if len(hits) else 'No hit yet' if len(onset) else 'No fault yet'
    a,b,c=st.columns(3)
    a.metric('False alarm epochs',int((flag & ~label).sum()))
    b.metric('Missed fault epochs',int((~flag & label).sum()))
    c.metric('First fault to alert',delay)
    st.caption('Scored against injected anomaly epochs. An alert establishes disagreement. The source identity remains unknown.')


def restore():
    upload=st.session_state.trace_file
    if upload is None:
        return
    try:
        if upload.size>4_000_000:
            raise ValueError('Trace exceeds the supported two-receiver run size.')
        saved=json.loads(upload.getvalue())
        preset,seed=replay_settings(saved)
        if saved!=json.loads(archive(preset,seed)):
            raise ValueError('Trace differs from the local model output.')
        st.session_state.preset=preset
        st.session_state.seed=seed
        st.session_state.pop('mission_id',None)
        st.session_state.restore_message='Trace verified. Replay starts at zero.'
    except (ValueError,UnicodeError,RecursionError) as exc:
        st.session_state.restore_message=str(exc)


def console():
    preset=st.sidebar.selectbox('Mission preset',list(PRESETS),key='preset')
    node=st.sidebar.radio('Inspect receiver',['RX-A','RX-B'],horizontal=True)
    with st.sidebar.expander('Playback settings'):
        seed=int(st.number_input('Scenario seed',0,99999,42,key='seed'))
        speed=st.select_slider('Playback speed',options=[1,2,5,10],format_func=lambda v:f'{v}×')
        focus=st.selectbox('Focus links',['All nodes','RX-A','RX-B','Station']+[f'SV-{i:02}' for i in range(1,11)])
        trails=st.checkbox('Show elapsed orbit trails')
        st.file_uploader('Restore exported mission',type='json',key='trace_file',on_change=restore)
        if 'restore_message' in st.session_state:
            st.caption(st.session_state.restore_message)
    try: mission=load(preset,seed)
    except ValueError as exc:
        st.error(str(exc)); return
    state=st.session_state
    if state.get('mission_id')!=mission.scenario_id:
        state.mission_id=mission.scenario_id
        state.clock=Clock()
        state.bookmark=None
        state.cursor=0
    clock=state.clock
    end=mission.end
    def seek(t):
        clock.seek(t)
        state.cursor=t
    def toggle():
        now=time.monotonic()
        if clock.running: seek(clock.read(now,end))
        else: clock.play(now,end,speed)
    if clock.running and clock.speed!=speed:
        clock.seek(clock.read(time.monotonic(),end))
        clock.play(time.monotonic(),end,speed)
    st.title('Mission control')
    st.caption(f'{preset}  /  Synthetic navigation  /  Colombo region  /  Seed {seed}')
    a,b,c,d=st.columns([1,1,1,3])
    a.button('Pause' if clock.running else ('Replay' if clock.epoch==end else 'Play'),on_click=toggle,use_container_width=True,type='primary')
    b.button('Step',on_click=lambda:seek(min(end,clock.read(time.monotonic(),end)+1)),use_container_width=True)
    c.button('Reset',on_click=seek,args=(0,),use_container_width=True)
    marks={'Baseline':12,'Disturbance window':36,'Sustained response':72,'Return window':86,'Assessment':120}
    def jump():
        seek(marks[state.bookmark])
        state.bookmark=None
    d.selectbox('Scene bookmark',list(marks),index=None,placeholder='Jump to a guided scene',key='bookmark',
        on_change=jump,label_visibility='collapsed')
    view=st.radio('Console view',['Constellation','Network topology','Evidence','Navigation tracks','Evaluation'],horizontal=True)
    @st.fragment(run_every=1.0 if clock.running else None)
    def frame():
        active=clock.running
        t=clock.read(time.monotonic(),end)
        if active and not clock.running:
            state.cursor=t
            st.rerun()
        state.cursor=t

        current=mission.receivers[node].iloc[t]
        row=received(mission,node,t)
        age=int(current.age_s)
        st.caption(f'{"Playing" if clock.running else "Paused"}  ·  T + {t:03} s  ·  {node} report #{int(row.sequence)}  ·  Telemetry age {age} s')
        if age: st.warning(f'Telemetry isolated. Receiver observations are held at T + {int(row.sequence)} s.')
        if view in ('Constellation','Network topology'):
            fig=network(mission,t,view=='Network topology',focus,trails)
            left,right=st.columns([2.3,1])
            right.subheader(node+' telemetry')
            right.metric('Filter decision',row.status)
            right.metric('Ranges received',int(row.range_count))
            right.metric('Position service','Unknown' if age else 'Usable' if row.position_usable else 'Unavailable')
            right.metric('Coast since update',f"{row.get('coast_s',0):.0f} s")
            left.plotly_chart(fig,use_container_width=True,key='network_view',config={'displaylogo':False,'scrollZoom':False})
            st.caption('◆ Navigation satellite   ● Receiver   ■ Telemetry station   ·   Blue links carry usable ranges. Teal links deliver receiver reports. Orbital heights compressed on globe.')
            if view=='Network topology':
                peers=['Station','RX-A','RX-B']+topology(mission,t)[0]
                a,b=st.columns(2)
                source=a.selectbox('From node',peers,index=3)
                target=b.selectbox('To node',peers,index=1)
                links=topology(mission,t)[2]
                if (source,target) in links:
                    st.write(f'{source} to {target} | Direct modeled link available')
                    if source.startswith('SV-'):
                        idx=int(source[3:])-1
                        rx=receiver_xyz(target,received(mission,target,t))
                        distance=np.linalg.norm(mission.satellites[t,idx]-rx)
                        fraction=np.isfinite(mission.ranges[target][:t+1,idx]).mean()
                        st.caption(f'Estimated one-way light time {1000*distance/299792458:.1f} ms. Valid ranges at {fraction:.1%} of epochs.')
                    else:
                        fraction=mission.receivers[source].delivered.iloc[:t+1].mean()
                        st.caption(f'Reports delivered {fraction:.1%}. One report per second with same-epoch delivery.')
                elif target=='Station' and source in mission.receivers:
                    drops=int((~mission.receivers[source].delivered.iloc[:t+1]).sum())
                    st.write(f'Terrestrial link isolated. {drops} reports dropped through this epoch.')
                else:
                    st.write('No usable range or directed telemetry link on this ordered pair.')
            st.markdown(f'**{node} · {row.action.replace("_"," ").capitalize().replace("gnss","GNSS")}**')
            reason=readable_reason(row.evidence) or row.evidence
            st.write(reason or 'Available checks are within their operating limits.')
            peer='RX-B' if node=='RX-A' else 'RX-A'
            peer_row=received(mission,peer,t)
            st.caption(f'{peer} comparison | {peer_row.status} at T + {int(peer_row.sequence)} s. Agreement alone cannot identify a source.')
        elif view=='Evidence':
            st.subheader('Verification matrix')
            st.caption(f'Receiver evidence sampled at T + {int(row.sequence)} s. Freshness evaluated at T + {t} s.')
            st.dataframe(matrix(row,age),use_container_width=True,hide_index=True)
            st.write(row.evidence or 'No rule raised an exception at this epoch.')
            st.caption('The synthetic Isolation Forest uses clean training seeds 100–107 and calibration seeds 200–204. No Doppler, source identity or navigation-signal authentication is measured.')
            with st.expander('Inspect last received report'):
                seq=int(row.sequence)
                st.dataframe(pd.DataFrame({'Satellite':[f'SV-{i+1:02}' for i in range(mission.satellites.shape[1])],
                    'Pseudorange (m)':mission.ranges[node][seq]}),hide_index=True,use_container_width=True)
                st.caption(f'Event {row.event_id} | Derived filter output from synthetic inputs.')
                st.json(json.loads(row.to_json()))
            st.subheader('Incident timeline')
            incident(mission,node,t)
        elif view=='Navigation tracks':
            st.plotly_chart(history(mission,node,t,view),use_container_width=True)
            st.caption('Local east–north estimates. Telemetry gaps break the lines. Unusable delivered predictions retain their full values.')
        else: evaluate(mission,node,t)
        st.slider('Mission time (s)',0,end,key='cursor',on_change=lambda:clock.seek(state.cursor))
    frame()
    with st.expander('Presenter notes and trace export'):
        st.write('For the guided case, choose Unknown disturbance and RX-A. Compare readings at 12 s and 36 s. Inspect the motion innovation and range residual, then check position service at 72 s. At 120 s, open Evaluation and compare all three errors. Repeat on RX-B as a control.')
        st.write('Finish with Recorded replay → M8T → Shield. Explain how rejecting measurements for too long can increase error. The recorded drive has no spoofing-positive labels.')
        if st.checkbox('Prepare instructor trace'):
            st.download_button('Download complete epoch trace',archive(preset,seed),'mission-trace.json','application/json')


def main():
    st.set_page_config(page_title='GNSS Shield · Mission control',layout='wide')
    st.markdown(STYLE,unsafe_allow_html=True)
    st.sidebar.title('GNSS Shield')
    workspace=st.sidebar.radio('Workspace',['Mission control','Recorded replay','Signal evidence','Command uplink'])
    if workspace!='Mission control' and 'clock' in st.session_state:
        clock=st.session_state.clock
        clock.seek(clock.read(time.monotonic(),120))
    if workspace=='Mission control': console()
    elif workspace=='Command uplink': uplink()
    elif workspace=='Recorded replay':
        st.title('Recorded replay')
        recorded_view()
    else:
        st.title('Signal evidence')
        st.caption('Digital I/Q analysis runs independently of navigation replay.')
        signal_view()


if __name__=='__main__':
    main()
