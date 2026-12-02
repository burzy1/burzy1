"""Generate public-profile graphics. Python standard library only."""
import json, os, urllib.request, urllib.error, datetime as dt, math, sys
from collections import Counter
from pathlib import Path
from html import escape
from xml.etree import ElementTree as ET
OWNER='burhanahmad878'
OUT=Path(__file__).resolve().parents[1]/'assets/premium'
COLORS=['#60a5fa','#a78bfa','#34d399','#fbbf24','#f472b6','#22d3ee','#94a3b8']

def request(path, query=None):
    url='https://api.github.com'+path
    headers={'Accept':'application/vnd.github+json','User-Agent':'public-profile-dashboard','X-GitHub-Api-Version':'2022-11-28'}
    if query is not None:
        headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
        headers['Content-Type']='application/json'
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers,data=json.dumps({'query':query,'variables':{'login':OWNER}}).encode() if query else None),timeout=30) as response:
        return json.load(response)

def text(x,y,value,size=16,color='#dce6f8',weight=400):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'
def rect(x,y,w,h,fill,rx=10,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def svg(w,h,title,body):
    panel=rect(1,1,w-2,h-2,"url(#bg)",18,'stroke="#293b60"')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title,quote=True)}"><title>{escape(title)}</title><defs><linearGradient id="bg" x2="100%" y2="100%"><stop stop-color="#111d37"/><stop offset="1" stop-color="#0b1223"/></linearGradient></defs><g font-family="Arial, Helvetica, sans-serif">{panel}{body}</g></svg>'
def write(name,content):
    ET.fromstring(content); OUT.mkdir(parents=True,exist_ok=True); (OUT/name).write_text(content,encoding='utf-8')
def heading(title,sub):
    return text(28,38,title,22,'#f1f5ff',700)+text(28,62,sub,13,'#a8b9d5')
def pending(name,title):
    if not (OUT/name).exists():
        write(name,svg(960,126,title,heading(title,'Waiting for the first successful GitHub Actions refresh.')+text(28,100,'No statistics have been fabricated.',13,'#60a5fa')))

def public_graphics(user,repos,languages):
    repos=[r for r in repos if not r.get('private') and not r.get('fork') and r.get('owner',{}).get('login')==OWNER]
    b=heading('Public engineering snapshot','Owned, non-fork public repositories • GitHub REST API')
    for i,(label,val) in enumerate([('Repositories',len(repos)),('Stars received',sum(r['stargazers_count'] for r in repos)),('Followers',user['followers']),('Public forks received',sum(r['forks_count'] for r in repos))]):
        x=28+i*230; b+=rect(x,84,214,99,'#172642')+text(x+16,128,val,32,'#60a5fa',700)+text(x+16,158,label,13,'#c0cde2')
    write('overview.svg',svg(960,208,'Public engineering snapshot',b))
    ranked=languages.most_common(); total=sum(languages.values())
    top=ranked[:6]; remaining=sum(v for _,v in ranked[6:]); top+= [('Other',remaining)] if remaining else []
    b=heading('Language distribution','Public owned non-fork repositories • source bytes, not proficiency')
    x=28
    for i,(name,n) in enumerate(top):
        w=904*n/total if total else 0; b+=rect(round(x,2),86,round(w,2),20,COLORS[i],0); x+=w
    for i,(name,n) in enumerate(top):
        x=28+(i%3)*302;y=142+(i//3)*34;b+=rect(x,y-12,12,12,COLORS[i],3)+text(x+20,y,f'{name[:25]}  {100*n/total:.1f}%',14)
    if not total:b+=text(28,145,'No language bytes returned.',15)
    write('languages.svg',svg(960,250,'Public repository language distribution',b))

def contribution_graphics(calendar):
    weeks=calendar['weeks']; days=sorted((d for w in weeks for d in w['contributionDays']),key=lambda d:d['date']); counts=[d['contributionCount'] for d in days]
    longest=run=0
    for n in counts:run=run+1 if n else 0;longest=max(longest,run)
    # A zero today does not break a streak that ended yesterday.
    current=0; tail=counts[:-1] if counts and not counts[-1] else counts
    for n in reversed(tail):
        if not n:break
        current+=1
    b=heading('Contribution activity','Visible GitHub contribution calendar • approximately one year')
    for i,(label,val) in enumerate([('Contributions',calendar['totalContributions']),('Active days',sum(n>0 for n in counts)),('Current streak',f'{current} days'),('Longest streak',f'{longest} days')]):
        x=28+230*i;b+=rect(x,80,214,72,'#172642')+text(x+12,111,val,23,'#a78bfa',700)+text(x+12,137,label,12,'#c0cde2')
    shades=['#1c2b44','#244b74','#326da2','#438bd0','#77c4ff']; levels={'NONE':0,'FIRST_QUARTILE':1,'SECOND_QUARTILE':2,'THIRD_QUARTILE':3,'FOURTH_QUARTILE':4}
    cell=min(15,904/max(1,len(weeks))); trail=[]
    for i,w in enumerate(weeks):
        for d in w['contributionDays']:
            x=28+i*cell;y=191+d['weekday']*cell
            idx=levels.get(d.get('contributionLevel'),0 if not d['contributionCount'] else 2)
            b+=rect(round(x,2),round(y,2),round(cell-3,2),round(cell-3,2),shades[idx],3)
            if d['contributionCount']:trail.append((x+(cell-3)/2,y+(cell-3)/2))
    if len(trail)>1:
        path='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in trail)
        b+=f'<style>@keyframes pulse{{0%{{stroke-dashoffset:180}}100%{{stroke-dashoffset:0}}}}.trail{{animation:pulse 5s linear infinite}}@media(prefers-reduced-motion:reduce){{.trail{{animation:none}}}}</style><path class="trail" d="{path}" fill="none" stroke="#a78bfa" stroke-width="1.5" opacity=".55" stroke-dasharray="12 168" stroke-linecap="round"/>'
    b+=text(28,321,'Less',12,'#a8b9d5')
    for i,c in enumerate(shades):b+=rect(70+i*17,309,12,12,c,3)
    b+=text(162,321,'More',12,'#a8b9d5')+text(400,321,'Animated trail follows active days; no simulated contributions.',12,'#a8b9d5')
    write('contributions.svg',svg(960,344,'GitHub contribution calendar and streaks',b))
    b=heading('Weekly coding activity','Contribution counts summed by calendar week')
    vals=[sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks];maximum=max(vals+[1]); step=886/max(1,len(vals)-1)
    for i in range(5):
        y=102+i*33; b+=f'<path d="M46 {y}H932" stroke="#293b60"/>'+text(10,y+4,round(maximum*(4-i)/4),10,'#a8b9d5')
    pts=[(46+i*step,234-132*v/maximum) for i,v in enumerate(vals)]
    if pts:
        path='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in pts);b+=f'<path d="{path} L{pts[-1][0]:.1f},234 L46,234 Z" fill="#60a5fa" opacity=".12"/><path d="{path}" stroke="#60a5fa" stroke-width="2.5" fill="none" stroke-linejoin="round"/>'
    if days:b+=text(46,261,days[0]['date'],12,'#a8b9d5')+text(835,261,days[-1]['date'],12,'#a8b9d5')
    write('activity.svg',svg(960,282,'Weekly GitHub contribution activity',b))

def main():
    user=request('/users/'+OWNER);repos=[];page=1
    while True:
        batch=request(f'/users/{OWNER}/repos?type=owner&per_page=100&page={page}');repos+=batch
        if len(batch)<100:break
        page+=1
    languages=Counter()
    for r in repos:
        if not r['private'] and not r['fork'] and r['owner']['login']==OWNER:languages.update(request('/repos/'+r['full_name']+'/languages'))
    public_graphics(user,repos,languages)
    try:
        q='query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}'
        result=request('/graphql',q)
        if result.get('errors'):raise RuntimeError('Contribution API declined the query')
        contribution_graphics(result['data']['user']['contributionsCollection']['contributionCalendar'])
    except (KeyError,TypeError,RuntimeError,urllib.error.URLError,TimeoutError) as exc:
        print('Contribution data unavailable; preserving last successful graphics.',file=sys.stderr)
        pending('contributions.svg','Contribution calendar');pending('activity.svg','Weekly activity')
        return 2
    return 0
if __name__=='__main__':sys.exit(main())
