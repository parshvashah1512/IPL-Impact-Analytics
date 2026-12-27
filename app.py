# IPL Impact Analytics — comparison and rolling peaks
from pathlib import Path
import pandas as pd
import numpy as np
from textwrap import dedent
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
IMPACT_OVERALL=['Player','Team','Season','Matches','Batting Innings','Bowling Innings','Smart Runs','Smart Wickets','Batting Impact','Batting Impact/Innings','Batting Impact/100B','Bowling Impact','Bowling Impact/Innings','Bowling Impact/100B','Total Impact','Total Impact/Innings','Total Impact/100B']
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

def rolling_peaks(raw, history, metric, years, min_active, min_matches=0, all_windows=False):
    """Reaggregate raw seasons for each calendar window, retaining valid metric values."""
    if raw.empty or history.empty or years < 1:
        return pd.DataFrame()
    raw=raw.copy()
    raw['Season']=pd.to_numeric(raw['Season'],errors='coerce')
    raw=raw.dropna(subset=['Season'])
    history=history.copy()
    history['Season']=pd.to_numeric(history['Season'],errors='coerce')
    records=[]
    for player_id,part in raw.groupby('ID'):
        h=history[history.ID.eq(player_id)].dropna(subset=['Season'])
        if h.empty:
            continue
        # A window ends on an observed season. Never invent a missing season.
        observed=set(h.Season.astype(int))
        first=min(observed)
        for end in sorted(observed):
            start=end-years+1
            if start < first:
                continue
            window=h[h.Season.between(start,end)]
            active=window.Season.nunique()
            if active < min_active:
                continue
            # A missing metric in an observed season makes the window incomplete.
            if window[metric].isna().any():
                continue
            subset=part[part.Season.between(start,end)]
            combined=aggregate(subset,False)
            if combined.empty:
                continue
            row=combined.iloc[0].to_dict()
            if pd.isna(row.get(metric)) or row.get('Matches',0)<min_matches:
                continue
            row.update({'Start season':start,'End season':end,'Seasons played':active})
            records.append(row)
    if not records:
        return pd.DataFrame()
    result=pd.DataFrame(records)
    lower=metric in LOWER
    result=result.sort_values([metric,'Start season','Player'],
                              ascending=[lower,True,True],na_position='last')
    if not all_windows:
        result=result.drop_duplicates('ID',keep='first')
    return result.reset_index(drop=True)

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
    if page=='Player Comparison':
        st.caption('Minimum thresholds apply to leaderboards. Comparisons use all selected seasons.')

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
    # Fit short tables to their content; cap long tables to keep scrolling usable.
    table_height=min(600, 50 + 35 * len(display))
    st.dataframe(display,hide_index=True,column_config=cfg,use_container_width=True,
                 height=table_height)
    if download:
        st.download_button('Download CSV',display.to_csv(index=False).encode(),file_name=key+'.csv',mime='text/csv',key=key+'download')

def show_compact_table(frame):
    # A native HTML table has no placeholder grid rows. Let wide tables scroll
    # horizontally without setting a fixed height.
    display=frame.rename(columns={'Total Impact/100B':'Total Impact/100 Balls',
                                  'Batting Impact/100B':'Batting Impact/100 Balls',
                                  'Bowling Impact/100B':'Bowling Impact/100 Balls'})
    integer_cols={'Season','Start Season','End Season','Seasons Played','Matches',
                  'Batting Innings','Bowling Innings','Runs','Wickets','100s','50s'}
    formatters={}
    for col in display:
        if pd.api.types.is_numeric_dtype(display[col]):
            if col in {'Season','Start Season','End Season'}:
                formatters[col]=lambda v: f'{v:.0f}'
            else:
                formatters[col]=(lambda v: f'{v:,.0f}') if col in integer_cols else (lambda v: f'{v:,.2f}')
    html=display.to_html(index=False,escape=True,na_rep='—',formatters=formatters,border=0)
    css="""
    <style>
    .impact-table {overflow-x:auto; width:100%; margin:0.5rem 0;}
    .impact-table table {border-collapse:collapse; width:max-content; min-width:100%;
                          color:inherit; font-size:0.9rem;}
    .impact-table th, .impact-table td {padding:0.55rem 0.75rem; text-align:right;
                                       white-space:nowrap; border-bottom:1px solid rgba(128,128,128,0.3);}
    .impact-table th {background:rgba(128,128,128,0.12); font-weight:600;}
    .impact-table th:first-child, .impact-table td:first-child {text-align:left;}
    </style>
    """
    st.markdown(dedent(css) + '<div class="impact-table">' + html + "</div>",
                unsafe_allow_html=True)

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
    st.subheader('Player Comparison')
    st.caption('Compare selected players using overall statistics, season-by-season analysis and rolling peaks.')
    # Compare only explicitly selected players. The sidebar player filter limits
    # the choices, and the leaderboard View setting does not affect this page.
    options=sorted(f.Player.dropna().unique())
    defaults=[p for p in players if p in options]
    names=st.multiselect('Compare players',options,default=defaults,key=mode+'compare')
    if not names:
        st.info('Select two or more players to compare their seasons and peaks.')
    else:
        selected_ids=f.loc[f.Player.isin(names),'ID'].unique()
        raw=f[f.ID.isin(selected_ids)]
        history=aggregate(raw,True).sort_values(['Season','Player'])
        career=aggregate(raw,False)
        metrics=(['Runs','Average','Strike Rate','100s','50s','Wickets',
                  'Bowling Average','Bowling SR','Economy'] if conventional else
                 ['Total Impact','Batting Impact','Bowling Impact','Smart Runs',
                  'Smart Wickets','Batting Impact/Innings','Bowling Impact/Innings',
                  'Batting Impact/100B','Bowling Impact/100B','Total Impact/100B',
                  'Total Impact/Innings','Runs','Average','Strike Rate','Wickets',
                  'Bowling Average','Bowling SR','Economy'])
        metrics=[m for m in metrics if m in history]
        metric=st.selectbox('Season chart metric',metrics,key=mode+'comparison_metric',
                            format_func=lambda m:m.replace('/100B','/100 Balls'))
        st.subheader('Combined selected seasons')
        columns=(['Player','Team','Matches','Batting Innings','Bowling Innings','Runs',
                  'Average','Strike Rate','100s','50s','Wickets','Bowling Average',
                  'Bowling SR','Economy'] if conventional else
                 [c for c in IMPACT_OVERALL if c!='Season'])
        if not conventional:
            priority=['Player','Team','Total Impact','Total Impact/Innings','Total Impact/100B']
            columns=list(dict.fromkeys(priority+columns))
        show_compact_table(career[columns])

        st.subheader('Season-by-Season Analysis')
        st.caption('Track each selected player’s performance across individual seasons. '
                   'Seasons with no recorded data are left blank.')
        chart=history.loc[:,['Season','Player',metric]].copy()
        chart[metric]=pd.to_numeric(chart[metric],errors='coerce')
        chart['Season']=pd.to_numeric(chart['Season'],errors='coerce')
        chart=chart.dropna(subset=['Season']).sort_values('Season')
        if not chart.empty and chart[metric].notna().any():
            wide=chart.pivot(index='Season',columns='Player',values=metric)
            # Explicit columns prevent unrelated players appearing in the chart.
            wide=wide.reindex(columns=[n for n in names if n in wide.columns])
            # Treat seasons as labels to prevent numeric formatting such as 2,016.
            wide.index=wide.index.astype(int).astype(str)
            wide.index.name='Season'
            st.line_chart(wide)
        else:
            st.info('No season values are available for this metric and selection. Try another metric.')
        season_cols=['Season']+columns
        season_display=history[season_cols].sort_values(['Player','Season'])
        show_compact_table(season_display)

        st.subheader('Rolling Peaks')
        st.caption('Analyse players’ best performances across consecutive calendar seasons. '
                   'Statistics are calculated using the combined totals from each qualifying window.')
        peak_metrics=(['Runs','Average','Strike Rate','100s','50s','Wickets',
                       'Bowling Average','Bowling SR','Economy'] if conventional else
                      ['Total Impact','Batting Impact','Bowling Impact','Smart Runs',
                       'Smart Wickets','Batting Impact/Innings','Bowling Impact/Innings',
                       'Batting Impact/100B','Bowling Impact/100B','Total Impact/100B',
                       'Total Impact/Innings','Runs','Average','Strike Rate','Wickets',
                       'Bowling Average','Bowling SR','Economy'])
        peak_metrics=[m for m in peak_metrics if m in history]
        peak_metric=st.selectbox('Peak Metric',peak_metrics,key=mode+'peak_metric',
                                 format_func=lambda m:m.replace('/100B','/100 Balls'))
        season_years=pd.to_numeric(raw['Season'],errors='coerce').dropna()
        max_window=max(1,int(season_years.max()-season_years.min()+1)) if not season_years.empty else 1
        peak_years=st.selectbox('Window Length (Years)',list(range(1,max_window+1)),
                                index=min(2,max_window-1),key='peak_years_'+str(max_window))
        min_active=st.number_input('Minimum Seasons Played',min_value=1,
                                   max_value=int(peak_years),value=int(peak_years),step=1,
                                   key='peak_active_'+str(peak_years))
        min_match=st.number_input('Minimum Matches Played',min_value=0,value=0,step=1,
                                  key='peak_min_matches')
        all_windows=st.checkbox('Show All Qualifying Windows',value=False,key='peak_all')
        peaks=rolling_peaks(raw,history,peak_metric,int(peak_years),int(min_active),
                            int(min_match),all_windows)
        if peaks.empty:
            st.info('No windows qualify. Try a shorter window or lower the minimums.')
        else:
            extra=['Matches','Batting Innings','Runs','Average','Strike Rate',
                   'Bowling Innings','Wickets','Bowling Average','Bowling SR','Economy']
            if not conventional:
                extra+=['Smart Runs','Smart Wickets','Batting Impact','Bowling Impact',
                        'Total Impact','Batting Impact/Innings','Bowling Impact/Innings',
                        'Total Impact/100B']
            priority=([] if conventional else ['Total Impact','Total Impact/Innings','Total Impact/100B'])
            cols=list(dict.fromkeys(['Player','Start season','End season','Seasons played']+
                                     priority+[peak_metric]+extra))
            peak_display=peaks[[c for c in cols if c in peaks]].rename(
                columns={'Start season':'Start Season','End season':'End Season',
                         'Seasons played':'Seasons Played'})
            show_compact_table(peak_display)
            st.download_button('Download peak statistics',peak_display.to_csv(index=False).encode(),
                               file_name='rollingpeaks.csv',mime='text/csv',key='peak_download')
        st.markdown("""
- Each window covers consecutive calendar years.
- By default, players must feature in every season within the window. Lower the minimum seasons requirement to allow gaps.
- Batting and bowling rates are calculated from combined statistics across the window.
- Lower bowling averages and economy rates rank higher.
""")
if page == 'Data & Methodology':
    st.markdown("""### Data Sources

- Conventional Stats: [Cricsheet](https://cricsheet.org/) ([ODC-BY 1.0](https://opendatacommons.org/licenses/by/1-0/)). Player IDs: [Cricsheet Register](https://cricsheet.org/register/).
- Impact & Smart Stats: ESPNcricinfo.

### Metrics

- **Conventional Stats** — Runs, wickets, average, strike rate, economy, etc., calculated from Cricsheet.
- **Smart Runs** — Runs adjusted for how difficult or valuable the scoring was.
- **Smart Wickets** — Wickets adjusted for batter quality and match situation.
- **Batting Impact** — How valuable a batting performance was.
- **Bowling Impact** — How valuable a bowling performance was.
- **Total Impact** — Batting Impact + Bowling Impact.

### Derived metrics

- **Impact/Innings** = Impact ÷ Innings
- **Impact/100 Balls** = (Impact ÷ Balls) × 100

### Data note

- Suryakumar Yadav — 269 vs 270 runs.
- Rashid Khan — 20 vs 21 wickets.
- ESPN's original Impact and Smart Stats remain unchanged.

Small differences in Total Impact may occur due to source rounding. Public redistribution of Smart Stats requires appropriate permission.
""")
