# IPL Impact Analytics (private prototype)

1. Extract the ZIP.
2. Open a terminal in the extracted folder.
3. Run `python -m pip install -r requirements.txt`.
4. Run `python -m streamlit run app.py`.

The app reads the included season_stats.csv and makes no API calls. The data covers 2008–2026, with 3,354 player-season-team records and 809 distinct players. Cricsheet has 1,243 match files. The provided match_stats.csv.gz contains conventional player-innings data for future work, but does not contain match-level impact. build_data.py regenerates the datasets from the three original user-provided archives/files if supplied as a directory argument.

11 player-season source discrepancies are flagged in the app. Conventional and API figures remain separate. Refer to the Data & Methodology tab for definitions. Public redistribution of ESPNcricinfo Smart Stats has not been authorized or verified; keep this local/private until permission is confirmed. Cricsheet attribution: https://cricsheet.org/ and its register https://cricsheet.org/register/ . See CRICSHEET_LICENSE.txt for the license included with the source archive.

The analytics module was checked against the supplied datasets, but the Streamlit UI was not run in the build environment because Streamlit is not installed there.
