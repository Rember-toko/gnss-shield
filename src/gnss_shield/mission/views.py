"""Offline globe and topology views of one mission epoch."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
import plotly.graph_objects as go

from .model import received, receiver_xyz
from gnss_shield.nav import lla_to_ecef

BLUE = '#87b9ff'
TEAL = '#60dfcd'
AMBER = '#f4c779'
GROUND = lla_to_ecef(6.85, 80.05, 20)
BG = '#101c2a'


def spherical(lon, lat, radius=1):
    lon, lat = np.deg2rad(lon), np.deg2rad(lat)
    return radius*np.array([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)])


@lru_cache(maxsize=1)
def earth():
    lon, lat = np.meshgrid(np.linspace(-180,180,49), np.linspace(-90,90,25))
    x,y,z = spherical(lon,lat)
    surface = go.Surface(x=x,y=y,z=z, surfacecolor=z*0, colorscale=[[0,'#23415a'],[1,'#23415a']],
                         showscale=False, hoverinfo='skip', lighting=dict(ambient=.9,diffuse=.4))
    traces = [surface]
    coast = json.loads(Path(__file__).with_name('coast.json').read_text())
    grid = [[(x,y) for x in range(-180,181,4)] for y in range(-60,61,30)]
    grid += [[(x,y) for y in range(-90,91,3)] for x in range(-180,180,30)]
    for lines, color in ((grid,'#3c5971'),(coast,'#90aeba')):
        coords = []
        for line in lines:
            coords.extend(np.round(spherical(*np.asarray(line).T,1.008).T,4))
            coords.append([None]*3)
        x,y,z = zip(*coords)
        traces.append(go.Scatter3d(x=x,y=y,z=z,mode='lines',line=dict(color=color,width=2),
                                   hoverinfo='skip',showlegend=False))
    return traces


def topology(mission, epoch):
    nodes=list(mission.receivers)
    sat_ids = [f'SV-{i+1:02}' for i in range(mission.satellites.shape[1])]
    links=[]
    for node in nodes:
        row=mission.receivers[node].iloc[epoch]
        for sat, value in zip(sat_ids,mission.ranges[node][epoch]):
            if np.isfinite(value):
                links.append((sat,node))
        if row.delivered:
            links.append((node,'Station'))
    return sat_ids,nodes,links


def network(mission, epoch, flat, focus, trails=False):
    sats,nodes,links=topology(mission,epoch)
    fig=go.Figure() if flat else go.Figure(data=earth())
    positions={}
    for i,(name,xyz) in enumerate(zip(sats,mission.satellites[epoch])):
        positions[name] = (i,2) if flat else xyz/np.linalg.norm(xyz)*1.43
    for i,name in enumerate(nodes):
        xyz=receiver_xyz(name,received(mission,name,epoch))
        positions[name]=(2+i*5,1) if flat else xyz/np.linalg.norm(xyz)*1.015
    positions['Station']=(4.5,0) if flat else GROUND/np.linalg.norm(GROUND)*1.02

    def trace(points, **kwargs):
        coords=np.asarray(points,dtype=object).T
        if flat:
            return go.Scatter(x=coords[0],y=coords[1],**kwargs)
        return go.Scatter3d(x=coords[0],y=coords[1],z=coords[2],**kwargs)

    for group,color in ((sats,BLUE),(nodes,TEAL)):
        pts=[]
        for a,b in links:
            if a in group and (focus=='All nodes' or focus in (a,b)):
                pts.extend([positions[a],positions[b],[None]*len(positions[a])])
        if pts:
            fig.add_trace(trace(pts,mode='lines',line=dict(color=color,width=1.5),hoverinfo='skip'))
    if trails and not flat and epoch:
        paths=[]
        for i in range(len(sats)):
            xyz=mission.satellites[:epoch+1:4,i]
            paths.extend(xyz/np.linalg.norm(xyz,axis=1)[:,None]*1.43)
            paths.append([None]*3)
        fig.add_trace(trace(paths,mode='lines',line=dict(color=BLUE,width=3),hoverinfo='skip'))
    for group,color,symbol in ((sats,BLUE,'diamond'),(nodes,TEAL,'circle'),(['Station'],AMBER,'square')):
        fig.add_trace(trace([positions[n] for n in group],text=group,
            mode='markers+text' if flat else 'markers',textposition='top center',
            marker=dict(color=color,size=9 if flat else 5,symbol=symbol),
            hovertemplate='%{text}<extra></extra>'))
    off=dict(visible=False)
    fig.update_layout(height=390,margin=dict(l=8,r=8,t=0,b=0),showlegend=False,
        paper_bgcolor=BG,plot_bgcolor=BG,font=dict(color='#dce7ee'),uirevision=mission.scenario_id+focus)
    if flat:
        fig.update_layout(xaxis=dict(visible=False,range=[-.6,9.6]),yaxis=dict(visible=False,range=[-.4,2.5]))
    else:
        eye=positions.get(focus,positions['RX-A'])
        eye=np.asarray(eye)/np.linalg.norm(eye)*1.65
        fig.update_layout(scene=dict(bgcolor=BG,xaxis=off,yaxis=off,zaxis=off,aspectmode='cube',
            camera=dict(eye=dict(zip(('x','y','z'),eye)))))
    return fig
