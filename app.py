import streamlit as st
import pandas as pd
from analytics import (load, aggregate, enrich, load_matches, conventional_aggregate,
                       BAT, BOWL, OVERALL, EXTRA_BAT, EXTRA_BOWL, CONV_BAT, CONV_BOWL)
st.set_page_config(page_title='IPL Impact Analytics',layout='wide')
@st.cache_data
def data():return load()
@st.cache_data
def match_data():return load_matches()
d=data()
st.title('IPL Impact Analytics')
st.caption('2008–2026 | Smart Stats & Impact: ESPNcricinfo API export • Conventional statistics: Cricsheet')
with st.sidebar:
    st.header('Filters')
    mode=st.radio('Data view',['Season & career impact','Match-filtered conventional stats'])
    view=st.radio('Group by',['Overall','By Season'])
    years=st.multiselect('Season(s)',sorted(d.Season.unique(),reverse=True),placeholder='All seasons')
    teams=st.multiselect('Team(s)',sorted(d.Team.unique()),placeholder='All teams')
    players=st.multiselect('Player(s)',sorted(d.Player.unique()),placeholder='All players')
    minimum=st.number_input('Minimum matches',min_value=0,value=0,step=1)
    st.caption('Empty selections include all values.')

def common(frame):
    for col,values in [('Season',years),('Team',teams)]:
        if values:frame=frame[frame[col].isin(values)]
    if players:frame=frame[frame.ID.isin(d.loc[d.Player.isin(players),'ID'])]
    return frame
f=common(d)
by=view=='By Season'
match_mode=mode.startswith('Match')
if match_mode:
    m,ap=match_data();m=common(m);ap=common(ap)
    with st.sidebar:
        opponents=st.multiselect('Opposition(s)',sorted(ap.Opposition.unique()))
        venues=st.multiselect('Venue(s)',sorted(ap.Venue.unique()))
        stage=st.selectbox('Stage',['All matches','League only','Playoffs only','Final only'])
        dates=st.date_input('Date range',value=(pd.to_datetime(ap.Date.min()).date(),pd.to_datetime(ap.Date.max()).date())) if not ap.empty else ()
        innings=st.selectbox('Innings',['Both','1st innings','2nd innings'])
    def match_filter(frame):
        for col,vals in [('Opposition',opponents),('Venue',venues)]:
            if vals:frame=frame[frame[col].isin(vals)]
        if stage!='All matches':
            cond={'League only':frame.Stage.eq('League'),'Playoffs only':frame.Stage.ne('League'),'Final only':frame.Stage.eq('Final')}[stage];frame=frame[cond]
        if isinstance(dates,(tuple,list)) and len(dates)==2:frame=frame[frame.Date.between(str(dates[0]),str(dates[1]))]
        return frame
    m=match_filter(m);ap=match_filter(ap)
    if innings!='Both':m=m[m.Innings.eq(1 if innings.startswith('1') else 2)]
    a=conventional_aggregate(m,ap,d,by)
    st.info('Conventional statistics only. Official Impact/Smart Stats are not available at match or innings level. Matches counts recorded appearances in the selected games, regardless of innings selection.')
    summary=[('Players',ap.ID.nunique()),('Matches',ap.Match.nunique()),('Seasons',ap.Season.nunique())]
else:
    with st.sidebar:
        exclude=st.checkbox('Exclude remaining source mismatches',value=False)
    if exclude:f=f[f['Conventional coverage']=='Matched totals']
    a=enrich(aggregate(f,by))
    summary=[('Players',f.ID.nunique()),('Seasons',f.Season.nunique()),('Source mismatches',(f['Conventional coverage']!='Matched totals').sum())]
a=a[a.Matches>=minimum]
for col,(label,value) in zip(st.columns(3),summary):col.metric(label,value)

# All controls have independent keys. Sort descending by default; low-is-good rates default ascending.
def leaderboard(kind,cols,default):
    q=a.copy()
    if kind=='Batting':
        x,y,z=st.columns(3);mi=x.number_input('Minimum innings',0,step=1,key='bi');mr=y.number_input('Minimum runs',0,step=1,key='br');mb=z.number_input('Minimum balls faced',0,step=1,key='bf');q=q[(q['Batting Innings']>0)&(q['Batting Innings']>=mi)&(q.Runs>=mr)&(q['Balls Faced']>=mb)]
    if kind=='Bowling':
        x,y,z=st.columns(3);mi=x.number_input('Minimum innings',0,step=1,key='wi');mw=y.number_input('Minimum wickets',0,step=1,key='ww');mb=z.number_input('Minimum balls bowled',0,step=1,key='wb');q=q[(q['Bowling Innings']>0)&(q['Bowling Innings']>=mi)&(q.Wickets>=mw)&(q['Balls Bowled']>=mb)]
    options=[c for c in cols if c in q and pd.api.types.is_numeric_dtype(q[c]) and c!='Source discrepancies' and c!='Season']
    x,y=st.columns(2)
    sort=x.selectbox('Rank by',options,index=options.index(default) if default in options else 0,key=mode+kind+'rank') if options else default
    order=y.selectbox('Order',['Highest first','Lowest first'],index=int(sort in ['Bowling Average','Bowling SR','Economy']),key=mode+kind+str(sort)+'order')
    if sort in q:q=q.sort_values([sort,'Player'],ascending=[order=='Lowest first',True],na_position='last')
    allcols=[c for c in cols if c in q]
    fixed=['Player','Team','Season']
    with st.expander('Choose columns'):
        chosen=st.multiselect('Statistics',[c for c in allcols if c not in fixed],default=[c for c in allcols if c not in fixed and c not in ['ESPN Runs','ESPN Wickets','ESPN Batting Innings','ESPN Bowling Innings']],key=mode+kind+'cols')
    q=q[[c for c in fixed if c in q]+chosen].reset_index(drop=True);q.insert(0,'Rank',q.index+1)
    floats=[c for c in q if any(k in c for k in ['Impact','Smart','Average','Rate','Economy','%','/','per ','Bowling SR','Balls per']) and pd.api.types.is_numeric_dtype(q[c])]
    config={c:st.column_config.NumberColumn(format='%.2f') for c in floats}
    st.caption(f'{len(q):,} records')
    st.dataframe(q,hide_index=True,use_container_width=True,column_config=config,height=650)
    st.download_button('Download CSV',q.to_csv(index=False).encode(),f'{kind.lower()}_ipl_stats.csv',key=mode+kind+'download')

if match_mode:
    tabs=st.tabs(['Batting','Bowling','Player Comparison','Data & Methodology'])
    with tabs[0]:leaderboard('Batting',CONV_BAT,'Runs')
    with tabs[1]:leaderboard('Bowling',CONV_BOWL,'Wickets')
    comparison,method=tabs[2:]
else:
    tabs=st.tabs(['Overall Impact','Batting','Bowling','Player Comparison','Data & Methodology'])
    with tabs[0]:leaderboard('Overall',OVERALL,'Total Impact')
    with tabs[1]:leaderboard('Batting',BAT+EXTRA_BAT,'Batting Impact')
    with tabs[2]:leaderboard('Bowling',BOWL+EXTRA_BOWL,'Bowling Impact')
    comparison,method=tabs[3:]
with comparison:
    names=st.multiselect('Compare players',sorted(a.Player.unique()),default=[p for p in players if p in set(a.Player)][:4],key=mode+'compare')
    if names:
        if match_mode:
            ids=d.loc[d.Player.isin(names),'ID']; history=conventional_aggregate(m[m.ID.isin(ids)],ap[ap.ID.isin(ids)],d,True); career=conventional_aggregate(m[m.ID.isin(ids)],ap[ap.ID.isin(ids)],d)
        else:
            history=enrich(aggregate(f[f.Player.isin(names)],True));career=enrich(aggregate(f[f.Player.isin(names)]))
        metrics=['Runs','Average','Strike Rate','Wickets','Bowling Average','Economy']+([] if match_mode else ['Smart Runs','Smart Wickets','Batting Impact','Bowling Impact','Total Impact','Total Impact/Match','Batting Impact/Innings','Bowling Impact/Innings'])
        metric=st.selectbox('Metric',metrics,index=0 if match_mode else 10,key=mode+'metric')
        if not history.empty:st.line_chart(history.pivot_table(index='Season',columns='Player',values=metric),x_label='Season',y_label=metric)
        columns=['Player','Matches','Runs','Average','Strike Rate','Wickets','Bowling Average','Economy']+([] if match_mode else ['Batting Impact','Bowling Impact','Total Impact','Total Impact/Match'])
        st.subheader('Combined selected seasons');st.dataframe(career[columns].round(2),hide_index=True,use_container_width=True)
        st.subheader('Season-by-season');st.dataframe(history[['Season']+columns].sort_values(['Player','Season']).round(2),hide_index=True,use_container_width=True)
    else:st.info('Select players to compare their careers or individual seasons.')
with method:
    st.markdown('''**Sources:** ESPNcricinfo Smart Stats (supplied API export), [Cricsheet](https://cricsheet.org/) and its [Register](https://cricsheet.org/register/). Contains information from Cricsheet made available under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/).

**Conventional stats:** calculated from regular innings; super overs excluded. The abandoned and replayed PBKS–DC match of May 8, 2025 (1473495) is excluded, matching official IPL season totals. Balls faced exclude wides; bowling runs exclude byes, leg-byes and penalties. Batting dots count non-wide balls with zero batter runs; bowling dots count legal balls with zero total runs. 3W/4W are exact and 5W includes five or more. Overs use cricket notation. Career averages and rates use summed numerators and denominators. 50+ conversion is hundreds divided by fifty-plus scores. Match explorer appearance counts derive from Cricsheet match player lists; one 2025 appearance count differs from the API (Shubham Dubey). Season matches use API counts. 

**Smart Stats:** original API totals preserved, including the three remaining source differences. Impact per match/innings uses API counts; cross-source impact per ball/over is suppressed when the selected records have a mismatch. Smart/actual ratios use API actual totals. No phase/opposition/venue/innings filter is applied to official Impact. Total impact may differ slightly from component sums due to source rounding.

**Access:** no live API calls. Public redistribution rights for Smart Stats remain unverified; keep the repository and app private until permission is confirmed.''')
    st.subheader('Remaining source differences')
    bad=d[d['Conventional coverage']!='Matched totals'][['Season','Player','Team','runs','Runs','wickets','Wickets','battedInnings','Batting Innings','bowledInnings','Bowling Innings','Audit note']].rename(columns={'runs':'API Runs','wickets':'API Wickets','battedInnings':'API Batting Innings','bowledInnings':'API Bowling Innings'})
    st.dataframe(bad,hide_index=True,use_container_width=True)
    st.markdown('Verification: [IPL – Priyansh Arya](https://www.iplt20.com/players/0764b948-a2b4-4c82-9455-4fb2665e844b/priyansh-arya/stats) · [IPL – Rashid Khan](https://www.iplt20.com/players/a724ac97-f4c9-4964-9846-c71d606fea0e/rashid-khan/stats) · [IPL – Suryakumar Yadav](https://www.iplt20.com/players/43655c81-eccb-4b7b-9f30-93d3ec933619/suryakumar-yadav/stats).')
