# IPL Impact Analytics V11 — self-contained application
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).parent
SUM_COLS=['matches','runs','wickets','battedInnings','bowledInnings','smartRuns','smartWickets','battingImpact','bowlingImpact','totalImpact','Runs','Balls Faced','Batting Dots','4s','6s','Dismissals','Batting Innings','Not Outs','100s','50s','Ducks','Balls Bowled','Runs Conceded','Bowling Dots','4s Conceded','6s Conceded','Wides','No Balls','Wickets','Bowling Innings','3W','4W','5W','Maidens']
RENAME={'matches':'Matches','runs':'ESPN Runs','wickets':'ESPN Wickets','battedInnings':'ESPN Batting Innings','bowledInnings':'ESPN Bowling Innings','smartRuns':'Smart Runs','smartWickets':'Smart Wickets','battingImpact':'Batting Impact','bowlingImpact':'Bowling Impact','totalImpact':'Total Impact'}
BAT=['Player','Team','Season','Matches','Batting Innings','Runs','Balls Faced','Dismissals','Average','Strike Rate','Balls per Boundary','Smart Runs','Batting Impact','Batting Impact/Innings','Batting Impact/100B']
BAT_LABELS={'Batting Innings':'Innings','Balls Faced':'Balls','Balls per Boundary':'Balls/Boundary','Batting Impact/Innings':'Impact/Innings','Batting Impact/100B':'Impact/100 Balls'}
BOWL=['Player','Team','Season','Matches','Bowling Innings','Balls Bowled','Runs Conceded','Wickets','Bowling Average','Bowling SR','Economy','Smart Wickets','Bowling Impact','Bowling Impact/Innings','Bowling Impact/100B']
BOWL_LABELS={'Bowling Innings':'Innings','Balls Bowled':'Balls','Bowling Average':'Average','Bowling SR':'Strike Rate','Bowling Impact/Innings':'Impact/Innings','Bowling Impact/100B':'Impact/100 Balls'}
OVERALL=['Player','Team','Season','Matches','Batting Innings','Bowling Innings','Runs','Average','Strike Rate','100s','50s','Wickets','Bowling Average','Bowling SR','Economy','Smart Runs','Smart Wickets','Batting Impact','Batting Impact/100B','Batting Impact/Innings','Bowling Impact','Bowling Impact/100B','Bowling Impact/Innings','Total Impact','Total Impact/100B','Total Impact/Innings']
# Display-only schemas: conventional inputs remain available for calculations and filters.
IMPACT_BAT=['Player','Team','Season','Matches','Batting Innings','Smart Runs','Batting Impact','Batting Impact/Innings','Batting Impact/100B']
IMPACT_BOWL=['Player','Team','Season','Matches','Bowling Innings','Smart Wickets','Bowling Impact','Bowling Impact/Innings','Bowling Impact/100B']
IMPACT_OVERALL=['Player','Team','Season','Matches','Batting Innings','Bowling Innings','Smart Runs','Smart Wickets','Batting Impact','Batting Impact/Innings','Batting Impact/100B','Bowling Impact','Bowling Impact/Innings','Bowling Impact/100B','Total Impact']
TIWARY_SCORECARD = 'https://www.cricbuzz.com/live-cricket-scorecard/16410/srh-vs-rps-22nd-match-indian-premier-league-2016'

def reconcile_season(d):
    d=d.copy()
    if 'Audit note' not in d: d['Audit note']=''
    d['Audit note']=d['Audit note'].fillna('').astype(str)
    # The April 26, 2016 scorecard lists Tiwary as 0* (0 balls), after Dhoni
    # fell on the final recorded delivery. No run/ball/dismissal changes.
    mask=(d.Season.eq(2016)&d.ID.eq(35390)&d.Team.eq('RPS')&
          d['Batting Innings'].eq(7)&d.battedInnings.eq(8)&d.Runs.eq(170)&
          d['Balls Faced'].eq(141)&d.Dismissals.eq(7))
    d.loc[mask,'Batting Innings']=8
    d.loc[mask,'Not Outs']=1
    d.loc[mask,'Conventional coverage']='Matched totals'
    d.loc[mask,'Audit note']='Scorecard correction: 0 not out (0 balls), 26 April 2016 vs SRH; eight innings, seven dismissals.'
    # These are differences in the archived API's conventional totals, not
    # missing ball counts. Independent published statistics confirm the counts.
    rashid, surya = verified_ball_exceptions(d)
    d.loc[rashid,'Audit note']='Verified denominator: 341 legal balls and 21 wickets (official IPL / Cricbuzz); API has 20 wickets. Original impact unchanged; per-ball rate uses verified balls.'
    d.loc[surya,'Audit note']='Verified denominator: 183 balls and 270 runs (Cricbuzz / official IPL); API has 269 runs. Original impact unchanged; per-ball rate uses verified balls.'
    return d

def verified_ball_exceptions(d):
    # Limit exceptions to the exact audited records, not all mismatches.
    rashid=(d.Season.eq(2026)&d.ID.eq(793463)&d.Team.eq('GT')&
            d.wickets.eq(20)&d.Wickets.eq(21)&d['Balls Bowled'].eq(341)&
            d['Runs Conceded'].eq(516)&d.bowledInnings.eq(17)&d['Bowling Innings'].eq(17))
    surya=(d.Season.eq(2026)&d.ID.eq(446507)&d.Team.eq('MI')&
           d.runs.eq(269)&d.Runs.eq(270)&d['Balls Faced'].eq(183)&
           d.battedInnings.eq(13)&d['Batting Innings'].eq(13))
    return rashid,surya

def load():
    d=reconcile_season(pd.read_csv(ROOT/'season_stats.csv'))
    duplicate_names=d.groupby('Player').ID.nunique()
    mask=d.Player.isin(duplicate_names[duplicate_names>1].index)
    d.loc[mask,'Player']=d.loc[mask,'Player']+' ('+d.loc[mask,'ID'].astype(str)+')'
    return d
def div(a,b):return a.div(b.replace(0,np.nan))
def aggregate(d,by_season=False):
    keys=['ID']+(['Season'] if by_season else [])
    if d.empty:return pd.DataFrame({c:pd.Series(dtype='object' if c in ['Player','Team','Season','HS','BBI','Overs'] else 'float64') for c in dict.fromkeys(BAT+BOWL+OVERALL+['ID','Source discrepancies','Dismissals','ESPN Runs','ESPN Wickets','ESPN Batting Innings','ESPN Bowling Innings'])})
    g=d.groupby(keys,dropna=False)
    t=g[SUM_COLS].sum(min_count=1)
    t['Player']=g.Player.last();t['Team']=g.Team.agg(lambda s:', '.join(sorted(set(s))))
    if not by_season:t['Season']=g.Season.agg(lambda s:', '.join(map(str,sorted(set(s)))))
    t['Source discrepancies']=g['Conventional coverage'].agg(lambda s:int((s!='Matched totals').sum()))
    t['HS']=g.HS.max()
    best=d[d['Bowling Innings']>0].sort_values(['BBI W','BBI R'],ascending=[False,True]).drop_duplicates(keys).set_index(keys)
    t=t.join(best[['BBI W','BBI R']]);t=t.reset_index().rename(columns=RENAME)
    # Null conventional / smart values remain null; zero wickets for actual bowling innings.
    for col in ['Wickets','ESPN Wickets']:
        t[col]=t[col].fillna(0)
    t['Average']=div(t.Runs,t.Dismissals); t['Strike Rate']=100*div(t.Runs,t['Balls Faced']); t['Bowling Average']=div(t['Runs Conceded'],t.Wickets);t['Bowling SR']=div(t['Balls Bowled'],t.Wickets);t['Economy']=6*div(t['Runs Conceded'],t['Balls Bowled']);
    t['Dot Ball %']=100*div(t['Batting Dots'],t['Balls Faced']);t['Boundary %']=100*div(t['4s']+t['6s'],t['Balls Faced']);t['Balls per Boundary']=div(t['Balls Faced'],t['4s']+t['6s']);t['Balls per Dismissal']=div(t['Balls Faced'],t.Dismissals)
    t['Bowling Dot %']=100*div(t['Bowling Dots'],t['Balls Bowled']);t['Bowling Boundary %']=100*div(t['4s Conceded']+t['6s Conceded'],t['Balls Bowled']);
    t['Overs']=t['Balls Bowled'].fillna(0).astype(int).map(lambda n:f'{n//6}.{n%6}');t['BBI']=t.apply(lambda r:f"{int(r['BBI W'])}/{int(r['BBI R'])}" if pd.notna(r['BBI W']) else '—',axis=1)
    t['Smart Runs/Actual Runs']=div(t['Smart Runs'],t['ESPN Runs']);t['Smart Wickets/Actual Wickets']=div(t['Smart Wickets'],t['ESPN Wickets'])
    t['Batting Impact/Innings']=div(t['Batting Impact'],t['ESPN Batting Innings']);t['Bowling Impact/Innings']=div(t['Bowling Impact'],t['ESPN Bowling Innings'])
    # Check each discipline separately: a bowling discrepancy should not hide a valid batting rate.
    bat_bad=(d['runs'].fillna(0).ne(d['Runs'].fillna(0))|d['battedInnings'].fillna(0).ne(d['Batting Innings'].fillna(0)))
    bowl_bad=(d['wickets'].fillna(0).ne(d['Wickets'].fillna(0))|d['bowledInnings'].fillna(0).ne(d['Bowling Innings'].fillna(0)))
    rashid,surya=verified_ball_exceptions(d)
    # Allow only verified denominators despite a run/wicket discrepancy.
    bat_bad=bat_bad & ~surya
    bowl_bad=bowl_bad & ~rashid
    flags=d[keys].assign(bat_bad=bat_bad,bowl_bad=bowl_bad).groupby(keys,dropna=False)[['bat_bad','bowl_bad']].any().reset_index()
    t=t.merge(flags,on=keys,how='left',validate='one_to_one')
    t['Batting Impact/100B']=(100*div(t['Batting Impact'],t['Balls Faced'])).where(~t.bat_bad)
    t['Bowling Impact/100B']=(100*div(t['Bowling Impact'],t['Balls Bowled'])).where(~t.bowl_bad)
    t['Total Impact/100B']=(100*div(t['Total Impact'],t['Balls Faced'].fillna(0)+t['Balls Bowled'].fillna(0))).where(~(t.bat_bad|t.bowl_bad))
    t=t.drop(columns=['bat_bad','bowl_bad'])
    t['Total Impact/Innings']=div(t['Total Impact'],t['ESPN Batting Innings'].fillna(0)+t['ESPN Bowling Innings'].fillna(0))
    return t

CONV_BAT=[c for c in BAT if not any(x in c for x in ('Smart','Impact','ESPN','discrepancies'))]
CONV_BOWL=[c for c in BOWL if not any(x in c for x in ('Smart','Impact','ESPN','discrepancies'))]

def apply_thresholds(frame, kind, matches=0, innings=0, count=0, balls=0):
    q=frame[frame.Matches>=matches]
    if kind=='Batting':
        return q[(q['Batting Innings']>0)&(q['Batting Innings']>=innings)&(q.Runs>=count)&(q['Balls Faced']>=balls)]
    if kind=='Bowling':
        return q[(q['Bowling Innings']>0)&(q['Bowling Innings']>=innings)&(q.Wickets>=count)&(q['Balls Bowled']>=balls)]
    return q[((q['Batting Innings'].fillna(0)+q['Bowling Innings'].fillna(0))>=innings)&(q.Runs.fillna(0)>=count)&(q['Balls Faced'].fillna(0)>=balls)]

import streamlit as st

st.set_page_config(page_title='IPL Impact Analytics', layout='wide')
st.title('IPL Impact Analytics')

@st.cache_data
def season_data():
    return load()

try:
    d=season_data()
except (OSError, ValueError, KeyError) as e:
    st.error(f'Cannot load season_stats.csv: {e}. Upload the project files to the repository root.')
    st.stop()

with st.sidebar:
    st.header('Filters')
    mode=st.radio('Data View',['Conventional Stats','ESPN Impact'],index=1)
    by=st.radio('View',['Overall','By Season'])=='By Season'
    st.subheader('Selections')
    years=st.multiselect('Season(s)',sorted(d.Season.unique(),reverse=True),placeholder='All seasons')
    teams=st.multiselect('Team(s)',sorted(d.Team.unique()),placeholder='All teams')
    players=st.multiselect('Player(s)',sorted(d.Player.unique()),placeholder='All players')

conventional=mode=='Conventional Stats'
sections=['Batting','Bowling']+([] if conventional else ['Overall Impact'])+['Player Comparison','Data & Methodology']
# Keep the navigation stable when switching data views, even if Overall Impact disappears.
if st.session_state.get('section') not in sections:
    st.session_state['section']='Batting'
page=st.radio('Section',sections,horizontal=True,key='section',label_visibility='collapsed')
with st.sidebar:
    st.subheader('Minimum Thresholds')
    minimum=st.number_input('Minimum Matches',min_value=0,value=0,step=1,key='min_matches')
    mi=st.number_input('Minimum Innings',min_value=0,value=0,step=1,key='min_innings_'+page)
    if page=='Bowling':
        mc=st.number_input('Minimum Wickets',min_value=0,value=0,step=1,key='min_wickets')
        mb=st.number_input('Minimum Balls Bowled',min_value=0,value=0,step=1,key='min_bowled')
    else:
        mc=st.number_input('Minimum Runs',min_value=0,value=0,step=1,key='min_runs_'+page)
        mb=st.number_input('Minimum Balls Faced',min_value=0,value=0,step=1,key='min_faced_'+page)
        if page in ('Overall Impact','Player Comparison'):
            st.caption('Innings combines batting and bowling innings; runs and balls faced refer to batting.')
    st.caption('Empty selections include all values.')

f=d.copy()
if years: f=f[f.Season.isin(years)]
if teams: f=f[f.Team.isin(teams)]
if players: f=f[f.Player.isin(players)]

def get_aggregate(season_view,selected=None):
    ff=f if selected is None else f[f.ID.isin(selected)]
    return aggregate(ff,season_view)

def qualified(frame,kind=page):
    return apply_thresholds(frame,kind,minimum,mi,mc,mb)

a=qualified(get_aggregate(by))

RATE_COLS={'Average','Strike Rate','Bowling Average','Bowling SR','Economy','Balls per Boundary'}
LOWER={'Bowling Average','Bowling SR','Economy','Balls per Boundary'}
LABELS=BOWL_LABELS
def show_table(q,kind,key,download=True):
    # Rename the actual frame, so browser, CSV, and table schema agree.
    labels=BAT_LABELS if kind=='Batting' else LABELS if kind=='Bowling' else {'Batting Impact/100B':'Batting Impact/100 Balls','Bowling Impact/100B':'Bowling Impact/100 Balls'}
    display=q.rename(columns=labels)
    cfg={}
    for col in q:
        label=labels.get(col,col)
        if col in RATE_COLS or 'Impact' in col or col.startswith('Smart'):
            cfg[label]=st.column_config.NumberColumn(label,format='%.2f',help=('Calculated from the supplied Impact total and verified balls or innings. A blank means undefined or unavailable, not zero.' if 'Impact/' in col else None))
        elif pd.api.types.is_numeric_dtype(q[col]):
            cfg[label]=st.column_config.NumberColumn(label,format='%d')
        else:
            cfg[label]=st.column_config.TextColumn(label)
    st.dataframe(display,hide_index=True,column_config=cfg,use_container_width=True,height=600)
    if download:
        st.download_button('Download CSV',display.to_csv(index=False).encode(),file_name=key+'.csv',mime='text/csv',key=key+'download')

def leaderboard(kind,columns,default):
    q=a.copy(); key=mode+kind
    options=[c for c in columns if c not in ['Season','Player','Team','Overs','BBI'] and c in q]
    sort=st.selectbox('Rank by',options,index=options.index(default),key=key+'sort',format_func=lambda c: BAT_LABELS.get(c,c) if kind=='Batting' else LABELS.get(c,c) if kind=='Bowling' else c)
    if q.empty:
        st.info('No records match these filters.');return
    q=q.sort_values([sort,'Player'],ascending=[sort in LOWER,True],na_position='last')
    q=q[columns].reset_index(drop=True);q.insert(0,'Rank',q.index+1)
    st.caption(f'{len(q):,} records')
    show_table(q,kind,key.replace(' ','_'))

if page=='Batting':
    st.subheader('Batting leaderboard')
    leaderboard('Batting',CONV_BAT if conventional else IMPACT_BAT,'Runs' if conventional else 'Batting Impact')
elif page=='Bowling':
    st.subheader('Bowling leaderboard')
    leaderboard('Bowling',CONV_BOWL if conventional else IMPACT_BOWL,'Wickets' if conventional else 'Bowling Impact')
elif page=='Overall Impact':
    leaderboard('Overall',IMPACT_OVERALL,'Total Impact')
elif page=='Player Comparison':
    options=sorted(a.Player.unique())
    names=st.multiselect('Compare players',options,default=[p for p in players if p in options],key=mode+'compare')
    if names:
        selected=d.loc[d.Player.isin(names),'ID']
        history=qualified(get_aggregate(True,selected)); career=qualified(get_aggregate(False,selected))
        metrics=['Runs','Average','Strike Rate','100s','50s','Wickets','Bowling Average','Bowling SR','Economy']
        if not conventional:metrics=[c for c in IMPACT_OVERALL if c not in ('Player','Team','Season')]
        metric=st.selectbox('Metric',metrics,index=0 if conventional else metrics.index('Total Impact'),key=mode+'metric')
        if not history.empty:
            chart=history.pivot_table(index='Season',columns='Player',values=metric)
            if not chart.empty:st.line_chart(chart)
        columns=['Player','Matches','Runs','Average','Strike Rate','100s','50s','Wickets','Bowling Average','Bowling SR','Economy']
        if not conventional:columns=[c for c in IMPACT_OVERALL if c!='Season']
        st.subheader('Combined selected seasons')
        show_table(career[columns],'Overall','careercomparison',False)
        st.subheader('Season by season')
        show_table(history[['Season']+columns].sort_values(['Player','Season']),'Overall','seasoncomparison',False)
    else:st.info('Select players to compare.')
if page == 'Data & Methodology':
    st.markdown("""### Data Sources

- **Conventional Stats:** Data derived from [Cricsheet](https://cricsheet.org/) ([ODC-BY 1.0](https://opendatacommons.org/licenses/by/1-0/)). Player identifiers from the [Cricsheet Register](https://cricsheet.org/register/).
- **Impact & Smart Stats:** ESPNcricinfo (supplied API export).

### ESPN Impact Metrics

ESPN Smart Stats evaluate performances in context, accounting for match pressure, opposition quality and playing conditions. Higher Smart Stats and Impact values generally indicate more valuable contributions.

**Smart Runs:** Context-adjusted runs that reflect the value of a batter's scoring. A run scored in a difficult situation may be worth more than a run scored in easier circumstances.

**Smart Wickets:** Context-adjusted wickets that reflect the quality of the dismissed batter and the importance of the dismissal in the match situation.

**Batting Impact:** Measures the value of a batting performance, considering runs, scoring rate and the pressure under which the innings was played.

**Bowling Impact:** Measures the value of a bowling performance, considering wickets, run prevention and the match situation.

**Total Impact:** Batting Impact + Bowling Impact. Small differences may occur due to rounding.

### Derived Impact Metrics

| Metric | Calculation |
|---|---|
| Batting Impact/Innings | Batting Impact ÷ batting innings |
| Bowling Impact/Innings | Bowling Impact ÷ bowling innings |
| Batting Impact/100 Balls | (Batting Impact ÷ balls faced) × 100 |
| Bowling Impact/100 Balls | (Bowling Impact ÷ legal balls bowled) × 100 |

Per-innings and per-100-ball figures are derived metrics, not official ESPN Smart Stats. For multiple seasons, rates are calculated from combined totals rather than averaging season rates. Rates with zero or unavailable denominators are left blank. Negative Impact values are retained.
""")


    st.caption('Data note: Conventional totals and ball counts use the corrected Cricsheet data. Two 2026 API totals differ from official IPL totals (Suryakumar Yadav: 269 vs 270 runs; Rashid Khan: 20 vs 21 wickets). Original ESPNcricinfo Smart Stats and Impact figures are unchanged. Public redistribution of Smart Stats requires appropriate permission.')
