# ruff: noqa: E501  (the embedded page has long lines)
"""preview page: frames from the video plus one self-contained html file."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg

from site2sim.flightlog import COLUMNS, Track

FRAME_WIDTH = 640


def extract_frames(video: Path, out_dir: Path, duration_s: float) -> list[float]:
    """one jpeg per second, 640 wide, into out_dir/frames. returns the times used."""
    frames = out_dir / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    times = [float(i) for i in range(int(duration_s))]
    for i, t in enumerate(times):
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-ss", str(t), "-i", str(video),
             "-frames:v", "1", "-vf", f"scale={FRAME_WIDTH}:-2", "-q:v", "3",
             str(frames / f"f{i:02d}.jpg")],
            check=True,
        )
    return times


def write_preview(track: Track, video: Path, out_dir: Path, frame_times: list[float]) -> Path:
    data = {
        "columns": list(COLUMNS),
        "rows": track.rows,
        "meta": track.meta,
        "frames": [{"t": t, "src": f"frames/f{i:02d}.jpg"} for i, t in enumerate(frame_times)],
        "video": Path(os.path.relpath(video, out_dir)).as_posix(),
    }
    blob = json.dumps(data).replace("</", "<\\/")
    p = out_dir / "preview.html"
    p.write_text(_PAGE.replace("/*DATA*/null", blob), encoding="utf-8")
    return p


_PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>flight log preview</title>
<style>
:root{--bg:#f6f7f9;--fg:#1c2128;--mut:#667085;--card:#fff;--line:#d8dce2;--a:#1f6feb;--b:#d9480f;--c:#2f9e44;--d:#ae3ec9}
@media (prefers-color-scheme:dark){:root{--bg:#14171c;--fg:#e6e9ee;--mut:#98a2b3;--card:#1d2128;--line:#363c46;--a:#58a6ff;--b:#ff8a50;--c:#56d364;--d:#d29bf0}}
*{box-sizing:border-box}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.4 system-ui,Segoe UI,sans-serif}
h1{font-size:18px;margin:0 0 4px}.sub{color:var(--mut);margin:0 0 14px}
.top{display:grid;align-items:start;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
@media(max-width:900px){.top{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px}
video{width:100%;display:block;border-radius:4px;background:#000}
canvas{width:100%;display:block}
.nums{display:grid;grid-template-columns:repeat(3,1fr);gap:6px 10px;margin:8px 0}
.nums div{font-variant-numeric:tabular-nums}.nums b{display:block;font-size:11px;color:var(--mut);font-weight:500}
.cap{color:var(--mut);font-size:12px;margin:2px 0 6px}
.frames{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin-top:8px}
.frames figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:6px;cursor:pointer}
.frames img{width:100%;display:block;border-radius:3px}
.frames figcaption{font-size:11px;color:var(--mut);margin-top:4px;font-variant-numeric:tabular-nums}
</style></head><body>
<h1>flight log preview</h1>
<p class="sub" id="sub"></p>
<div class="top">
  <div class="card"><video id="v" controls muted preload="auto"></video></div>
  <div class="card">
    <div class="cap">ground track in local metres, east and north of the first point (flat approximation, not a map)</div>
    <canvas id="map" width="560" height="320"></canvas>
    <div class="nums" id="nums"></div>
    <canvas id="plots" width="560" height="260"></canvas>
  </div>
</div>
<h2 style="font-size:15px;margin:18px 0 0">frames, one per second (click to seek)</h2>
<div class="frames" id="frames"></div>
<script>
const D = /*DATA*/null;
const C = Object.fromEntries(D.columns.map((c,i)=>[c,i]));
const R = D.rows, T = R.map(r=>r[0]);
const lat0 = R[0][C.lat_deg], lon0 = R[0][C.lon_deg];
const M_LAT = 111320, M_LON = 111320*Math.cos(lat0*Math.PI/180);
const XY = R.map(r=>[(r[C.lon_deg]-lon0)*M_LON,(r[C.lat_deg]-lat0)*M_LAT]);
const css = n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const v = document.getElementById('v'); v.src = D.video;
const vm = D.meta.video;
document.getElementById('sub').textContent =
  `${D.meta.source} | ${D.meta.license} | ${vm.width}x${vm.height} at ${vm.fps} fps, ${vm.duration_s} s, ${vm.frame_count} frames | ${R.length} position samples | alt is ${D.meta.alt_kind}`;

function at(t, col){ // linear interpolation, null when unknown
  const i = C[col];
  if (t <= T[0]) return R[0][i];
  if (t >= T[T.length-1]) return R[R.length-1][i];
  let k = 1; while (T[k] < t) k++;
  const a = R[k-1][i], b = R[k][i];
  if (a == null || b == null) return a ?? b;
  const f = (t-T[k-1])/(T[k]-T[k-1]); return a+(b-a)*f;
}
function xyAt(t){
  const lo=at(t,'lon_deg'), la=at(t,'lat_deg');
  return (lo==null||la==null)?null:[(lo-lon0)*M_LON,(la-lat0)*M_LAT];
}
const fmt=(x,d)=>x==null?'-':x.toFixed(d);

function drawMap(t){
  const c=document.getElementById('map'), g=c.getContext('2d'), W=c.width,H=c.height,P=34;
  g.clearRect(0,0,W,H);
  const xs=XY.map(p=>p[0]), ys=XY.map(p=>p[1]);
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
  const span=Math.max(x1-x0,y1-y0,10), cx=(x0+x1)/2, cy=(y0+y1)/2;
  const s=(Math.min(W,H)-2*P)/span;
  const px=x=>W/2+(x-cx)*s, py=y=>H/2-(y-cy)*s;
  g.strokeStyle=css('--line'); g.fillStyle=css('--mut'); g.font='11px system-ui'; g.lineWidth=1;
  g.strokeRect(0.5,0.5,W-1,H-1);
  const nice=[1,2,5,10,20,50,100,200,500].find(n=>n*s>60)||500;
  g.beginPath(); g.moveTo(12,H-14); g.lineTo(12+nice*s,H-14); g.stroke();
  g.fillText(nice+' m',12,H-20); g.fillText('N up',W-40,16);
  g.strokeStyle=css('--a'); g.lineWidth=2; g.beginPath();
  XY.forEach((p,i)=>i?g.lineTo(px(p[0]),py(p[1])):g.moveTo(px(p[0]),py(p[1]))); g.stroke();
  g.fillStyle=css('--c'); g.beginPath(); g.arc(px(XY[0][0]),py(XY[0][1]),4,0,7); g.fill();
  g.fillStyle=css('--mut'); g.fillText('start',px(XY[0][0])+7,py(XY[0][1])+4);
  const m=xyAt(t); if(m){ g.fillStyle=css('--b'); g.beginPath(); g.arc(px(m[0]),py(m[1]),6,0,7); g.fill(); }
}
const PLOTS=[
  {title:'altitude (m)',lines:[['alt_m','--a','alt'],['rel_alt_m','--c','rel']]},
  {title:'attitude (deg)',lines:[['roll_deg','--b','roll'],['pitch_deg','--c','pitch'],['yaw_deg','--d','yaw']]},
];
function drawPlots(t){
  const c=document.getElementById('plots'), g=c.getContext('2d'), W=c.width,H=c.height;
  g.clearRect(0,0,W,H); g.font='11px system-ui';
  const t1=T[T.length-1];
  PLOTS.forEach((p,k)=>{
    const top=k*(H/2)+6, h=H/2-30, left=42, w=W-left-10;
    const vals=p.lines.flatMap(l=>R.map(r=>r[C[l[0]]]).filter(x=>x!=null));
    let lo=Math.min(...vals), hi=Math.max(...vals); if(hi-lo<1){lo-=.5;hi+=.5}
    const X=tt=>left+tt/t1*w, Y=y=>top+h-(y-lo)/(hi-lo)*h;
    g.strokeStyle=css('--line'); g.lineWidth=1; g.strokeRect(left+.5,top+.5,w,h);
    g.fillStyle=css('--mut'); g.fillText(hi.toFixed(1),4,top+10); g.fillText(lo.toFixed(1),4,top+h);
    g.fillText(p.title,left+4,top+h+14);
    p.lines.forEach((l,j)=>{
      g.strokeStyle=css(l[1]); g.lineWidth=1.5; g.beginPath(); let on=false;
      R.forEach(r=>{const y=r[C[l[0]]]; if(y==null){on=false;return}
        on?g.lineTo(X(r[0]),Y(y)):g.moveTo(X(r[0]),Y(y)); on=true;}); g.stroke();
      g.fillStyle=css(l[1]); g.fillText(l[2],left+w-130+j*42,top+h+14);
    });
    g.strokeStyle=css('--b'); g.lineWidth=1; g.beginPath();
    g.moveTo(X(Math.min(t,t1)),top); g.lineTo(X(Math.min(t,t1)),top+h); g.stroke();
  });
}
function nums(t){
  const vn=at(t,'vn_ms'), ve=at(t,'ve_ms');
  const sp=(vn==null||ve==null)?null:Math.hypot(vn,ve);
  const items=[['latitude',fmt(at(t,'lat_deg'),7)],['longitude',fmt(at(t,'lon_deg'),7)],['time',fmt(t,2)+' s'],
    ['altitude',fmt(at(t,'alt_m'),1)+' m'],['rel. altitude',fmt(at(t,'rel_alt_m'),1)+' m'],['speed',fmt(sp,2)+' m/s'],
    ['roll',fmt(at(t,'roll_deg'),1)+' deg'],['pitch',fmt(at(t,'pitch_deg'),1)+' deg'],['yaw',fmt(at(t,'yaw_deg'),1)+' deg']];
  document.getElementById('nums').innerHTML=items.map(([a,b])=>`<div><b>${a}</b>${b}</div>`).join('');
}
function draw(){ const t=v.currentTime||0; drawMap(t); drawPlots(t); nums(t); }
(function loop(){ draw(); requestAnimationFrame(loop); })();
document.getElementById('plots').addEventListener('click',e=>{
  const r=e.target.getBoundingClientRect(), x=(e.clientX-r.left)/r.width*e.target.width;
  const f=(x-42)/(e.target.width-52); if(f>=0&&f<=1) v.currentTime=f*T[T.length-1];
});
document.getElementById('frames').innerHTML=D.frames.map(f=>{
  const la=at(f.t,'lat_deg'), lo=at(f.t,'lon_deg'), al=at(f.t,'alt_m');
  return `<figure data-t="${f.t}"><img src="${f.src}" alt="frame at ${f.t} s"><figcaption>${f.t.toFixed(0)} s | ${fmt(la,6)}, ${fmt(lo,6)} | ${fmt(al,1)} m</figcaption></figure>`;
}).join('');
document.getElementById('frames').addEventListener('click',e=>{
  const f=e.target.closest('figure'); if(f){ v.currentTime=+f.dataset.t; window.scrollTo({top:0,behavior:'smooth'}); }
});
</script></body></html>
"""
