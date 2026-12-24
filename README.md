# IPL Impact Analytics v2 — private prototype

## Update the deployed Streamlit app
Extract the ZIP and upload its files to the root of the existing private GitHub repository, replacing the old files. Branch: `main`; entrypoint: `app.py`. Include the new `appearances.csv.gz` file. The optional `.streamlit/config.toml` forces a light theme. Streamlit Cloud installs requirements automatically; no local Python installation required. No API keys are required.

## Data audit
- 19 seasons, 3,354 player-season-team records, 809 players.
- Exclude abandoned/replayed May 8, 2025 PBKS–DC match (1473495), whose performances were removed from official IPL season totals. Eight mismatches disappear. 1,242 match files with regular-innings deliveries remain.
- The remaining three differences are preserved and documented: 2016 Saurabh Tiwary (7 recorded innings vs API 8); 2026 Suryakumar Yadav (270 runs vs API 269); 2026 Rashid Khan (21 wickets vs API 20). Official IPL player pages confirm the latter two Cricsheet totals. Tiwary's eighth innings was not established.
- Season match counts use the API. Match-filtered conventional mode uses the Cricsheet player lists; Shubham Dubey 2025 has one extra recorded appearance compared with the API. No unverified manual alteration.
- Official Impact/Smart Stats are unchanged. Rates spanning conflicting sources are suppressed where appropriate. Match-filtered conventional mode never presents Smart Stats.

## Sources
Cricsheet (https://cricsheet.org/) and its Register (https://cricsheet.org/register/). Contains information made available under the ODC Attribution License (https://opendatacommons.org/licenses/by/1-0/); see CRICSHEET_LICENSE.txt. Smart Stats from user-supplied ESPNcricinfo API export. Keep the app and data private until public redistribution rights are verified.

Verification: https://www.livemint.com/sports/cricket-news/ipl-removes-stats-of-punjab-kings-delhi-capitals-players-from-abandoned-pbks-vs-dc-tie-creates-confusion-11747221100812.html ; https://www.iplt20.com/players/0764b948-a2b4-4c82-9455-4fb2665e844b/priyansh-arya/stats ; https://www.iplt20.com/players/a724ac97-f4c9-4964-9846-c71d606fea0e/rashid-khan/stats ; https://www.iplt20.com/players/43655c81-eccb-4b7b-9f30-93d3ec933619/suryakumar-yadav/stats .

`build_data.py` regenerates the datasets from the three original user-provided files in the supplied directory. `test_analytics.py` validates the packaged calculations. Streamlit UI not executed in the build environment (Streamlit unavailable); Python compilation and dataframe calculations tested.
