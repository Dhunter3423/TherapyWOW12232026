# Therapy Week over Week dashboard

The weekly dashboard for the Therapy line of business at Care Options for Kids (OT, PT and speech, across Texas, Colorado, Arizona, Nevada and Idaho). It's built on the same framework as the Schools+ and ABA WOW dashboards, with its own repo, its own Netlify site and its own shared storage.

## What's in this repo

```
index.html                     the dashboard (one file, nothing to build)
data/baseline.json             built-in data: the SLDR run 11/27/2026, condensed
netlify.toml                   tells Netlify how to publish (no settings to type in)
package.json                   one dependency (@netlify/blobs), installed by Netlify
netlify/functions/imports.mjs  shared uploads    /api/imports
netlify/functions/targets.mjs  shared targets    /api/targets
src/dashboard.html             source for index.html
assets/cofk-logo.png           the Care Options for Kids logo (also embedded in index.html)
assets/cofk-mark.png           the flower mark on its own (browser tab icon)
tools/sldr-core.cjs            the SLDR parser (used by the page and the tools)
tools/build.mjs                rebuilds index.html after editing src/ or the parser
tools/condense_sldr.mjs        rebuilds data/baseline.json from a new report
```

## Setting it up (one time)

### 1. Create the GitHub repo

1. On GitHub, click **New repository** and name it (for example `therapy-wow-dashboard`). Make it **Private**. Don't add a README; this repo already has one.
2. On the empty repo page, click **uploading an existing file**.
3. Unzip `TherapyWOW_GitHub.zip` on your computer. Open the unzipped folder, select **everything inside it** (the `index.html` file plus the `assets`, `data`, `netlify`, `src` and `tools` folders and the other files) and drag it all onto the GitHub page.
   - Drag the **contents** of the folder, not the folder itself. `index.html` must end up at the top level of the repo.
   - Drag the folders as folders. GitHub keeps `netlify/functions/` intact that way. If that folder goes missing, shared storage stops working.
4. Click **Commit changes**.

Check: the repo's front page should list `index.html`, `netlify.toml`, `package.json`, `README.md` and the folders `assets`, `data`, `netlify`, `src`, `tools`. Clicking into `netlify` should show a `functions` folder holding two `.mjs` files.

### 2. Create the Netlify site

1. In Netlify, go to **Add new site** > **Import an existing project** > **GitHub**, and pick the new repo.
2. Leave every build setting as Netlify fills it in. `netlify.toml` supplies them: no build command, publish directory `.`, functions directory `netlify/functions`.
3. Click **Deploy**. Under **Site configuration** > **Change site name** you can pick the address (for example `therapywow`).

### 3. Check the deploy

Open `https://<your-site>.netlify.app/api/targets` in a browser tab.

- If you see the word `null` (or some JSON), the functions are live and everything is shared. The dashboard's badge reads **Shared**.
- If you see a Netlify "Page not found", the functions didn't deploy. The dashboard shows a red banner and the badge reads **This browser**. Check that `netlify/functions/` exists in the repo exactly as described above. No data is lost; fix the repo and the next deploy picks everything up.

## Weekly use

**Upload the new report on the page.** Click **Upload SLDR** (or drag the file onto the page) and give it the Service Line Detail Report exactly as it downloads: the `.zip` or the `.csv` inside it. The browser reads the report itself (a 370MB report takes about 10 seconds). Only weekly totals and counts are sent to the site, never client names or record numbers. Everyone who opens the dashboard sees the upload.

- When reports overlap, the newest upload owns each week it covers, so you can upload a full-year report or just the last few weeks.
- **Targets & settings** lists every stored report, and you can remove one there.
- Schools rows (`SCSC`, `School - Staffing`), test clients, scheduled-only lines and non-clinical lines are dropped automatically, and the page tells you how many.

**Targets & settings** also holds the weekly targets (visits, revenue, margin, missed rate, revenue per visit), the weekly visit target for each state, and the clinician margin settings (burden, break-even, minimum visits). They're saved for everyone.

## How the numbers are defined

| Measure | Definition |
| --- | --- |
| Completed visits | SLDR lines on the selected billable statuses (default Billed and Held), excluding missed visits. Lines still at Clinical Status "Scheduled Visit" (often with no clinician) and "Non-Clinical" lines are not visits and are left out of every figure. Visits with notes in progress (Working, Pending QA, Ready to Send, Pending MD Signature) are counted. |
| Revenue | **Expected Amount**, not Total Billed. Therapy is mostly Medicaid, so gross charges run far above what's collectable. Total Billed is kept as "charges". |
| Realisation | Revenue over gross charges |
| Gross margin | Revenue minus Total Paid (clinician pay), over revenue. This is a direct wage margin; add a burden rate in Targets for loaded margin. |
| Active clinicians | Distinct clinicians with a visit that week ("Unassigned" excluded) |
| Active clients | Distinct clients with at least one completed visit that week. Only the count is kept. Follows the week, state and branch filters. |
| Missed visit rate | Missed visits over scheduled visits (delivered plus missed). Revenue at risk is the Expected Amount on missed lines. |
| Week | The report's `Week Ending` (Saturday) |
| Credential | The `License` column; clinicians with several licenses are grouped as Multi-license |

**Totals and averages.** The detail tables (scorecard, branch, payer, clinician, weekly) end with a **Total** row and an **Average** row. In the Total row, rates such as margin and revenue per visit are weighted by volume. The Average row is a simple mean across the rows listed, so every branch (or payer, clinician, week) counts equally.

**Section filters.** Every section has a **Filter this section** button. It can set its own state, branch, service line, credential, insurance type and payer, separate from the filters at the top of the page. A section with its own filter shows an "Own filter" tag. **Follow page filters** puts it back. Weeks and billable status always follow the page, and so do the KPI tiles.

## Week ending and Day views

**View by** at the top of the filters switches between them.

- **Week ending** (default): everything is by the report's Week Ending (Saturday), as before.
- **Day**: pick exact dates (From date, To date) or 7, 14, 30, 90 days or YTD. The KPI tiles show the selected dates as one period, compared with the same number of days immediately before. The trend charts (visits, revenue, margin, revenue per visit, missed rate, active clients) plot each day, and Weekly metrics becomes Daily metrics. Active clinicians and clients are averages per working day.
- In Day view, the scorecard, geography, payers, clinicians, missed reasons, budget by office and year over year use the week-ending totals for the weeks that contain the selected dates. A note at the top says which weeks.
- Daily figures use the Schedule Date and add up exactly to the week-ending totals. The daily detail carries every filter except Comp model (it has no clinician), so that filter applies to the weekly sections only.
- Daily budget: each weekday gets 1/weekdays of its month; weekends get none. Fridays run well below Tuesday to Thursday in practice, so compare single days loosely and periods closely.
- Daily detail arrived with this version. Reports uploaded before it have none; upload them again to see those weeks by day.

## Budget

`data/budget.json` holds the budget at office grain (NetSuite department) by month, for FY2026 and FY2027, plus the map from each SLDR branch to its office. It is built from the Therapy budget workbook:

```bash
pip install openpyxl
python3 tools/extract_budget.py "2027_Therapy_Budget_Workbook_15.xlsx"
```

FY2027 comes from the CO, TX, NV_ID and AZ 4Wall tabs (revenue, gross profit) and the Regional Distribution Budget (visits). FY2026 comes from the workbook's Data 2026 Budget tab, and ties to its state totals. TXTH - League City N is not on the workbook's Map tab, so the script assigns it to League City.

**FY2027 final budget.** The final operator budget replaces FY2027 (FY2026 and the branch map stay from the workbook):

```bash
python3 tools/extract_budget_final.py "2027_Therapy_Internal_Budget_vFinal_Operator_Copy.xlsx"
```

It reads each state's monthly revenue, cost of sales, gross profit, SG&A (with its account lines), 4-Wall EBITDA, clinicians and visits, plus office revenue, GP and visits. Totals: revenue $89,587,169, gross profit $30,706,704 (34.3%), visits 739,326, SG&A $9,997,866, 4-Wall EBITDA $20,708,838. Idaho and Nevada are one budget state (ID/NV).

- **Weekly budget:** each month's budget is spread over its weekdays (Mon to Fri). A week that straddles two months takes the weekdays it holds from each. Holidays are not removed.
- **Where it shows:** a Budget line on the weekly visits and revenue charts; a "% of budget" pill on the Visits and Revenue tiles (when no manual target is set); Budget visits and vs budget on the state scorecard; **Budget vs actual by office** (visits, revenue, variance $ and %, rev/visit, clinician GM next to budget GM, direct labor %); budget revenue and variance on Branch detail where a branch is its own office; budget columns in Weekly metrics; and a weekly budget GM line on the margin chart.
- **Filters:** the budget compares under state and branch filters only. A service line, credential, employment, comp model, insurance or payer filter hides it, with a note saying why. A Texas branch that shares its office with another branch shows "in office"; read it in the office table.
- **Two kinds of margin:** clinician GM (revenue minus clinician pay) and budget GM (facility, fully loaded) sit side by side and are never blended.
- **Colorado 2026:** the 2026 office budgets use the office split from before Colorado moved onto the billing system in September 2026, so read Colorado at state level for 2026. The 2027 budget uses the new split.

### Budget section (top of the page)

- **Year picker:** FY2026 or FY2027. It opens on the latest year that has actuals, so it moves to FY2027 by itself once a January SLDR is uploaded.
- **Budget pacing:** for each measure, the full-year budget, the budget to date, the actual to date, the variance, % of the full year reached, and a full-year pace (year to date plus the rest of the budget at the same attainment). The budget to date counts whole months, plus the current month pro-rated by weekdays to the report date.
- **Like for like:** visits, revenue and revenue per visit compare directly. Gross profit and gross margin use the **loaded** actual (revenue minus clinician pay plus the labor burden), against budget gross profit. Direct labor % compares with budget cost of sales %. The unloaded clinician GM is never compared with budget.
- **Clinicians:** budget is month-end clinicians; actual is clinicians with at least one visit, averaged per week in the month. Actual runs below headcount (PRN and part-time staff), so read the trend, not the gap. Clinicians, SG&A and EBITDA are budgeted by state, so they show for a whole state or the company only, and only in FY2027.
- **SG&A and 4-Wall EBITDA** are budget only until a monthly NetSuite P&L upload is added.
- **States that joined mid-year:** a state counts from the first full month it is on this report (Colorado from September 2026, Arizona from July 2026). Earlier months leave both budget and actual, so 2026 is not a false miss.
- **Monthly actual vs budget:** visits, revenue, margin (loaded vs budget GM), clinicians, or visits per clinician per week, by calendar month.
- **Revenue variance, volume vs rate:** each month's gap to budget = volume effect (visits over or under budget, at budget revenue per visit) + rate effect (revenue per visit over or under budget, on actual visits). The two add up to the gap.
- **Budget P&L by state:** the full FY2027 budget (revenue, gross profit, SG&A, 4-Wall EBITDA, visits, January and December clinicians). Hover a state for its SG&A lines.
- **Year to date by state and office:** every office in one table, with run rate (latest 4 complete weeks), FY2027 budget visits per week, and the lift needed to reach it.
- **Office filter:** in the filter bar, between State and Branch. It covers both Texas branches that share an office (Austin N and S, for example), so the budget compares for every office.

## Location report (PDF)

**Location report** in the toolbar builds a print-ready report from the page's current dates, view and filters:

- **Locations:** the company, the company plus each state, the company plus each office, or any single state, office or branch. A multi-page report opens with a cover listing every location's visits, revenue, variance to budget, loaded margin and missed rate.
- **Sections:** by default each location fits on one landscape page: headline KPIs, budget pacing, monthly actual vs budget, weekly visits, weekly revenue. Margin, missed visits, active clients, branch detail, payer detail and missed reasons can be added (they add pages). The company page can also carry the all-offices budget table and the budget P&L. The choices are remembered in the browser.
- **Saving:** the report opens in a new tab. Click **Save as PDF / Print** and choose Save as PDF (landscape letter is preset). If the browser blocks the new tab, the report downloads as an HTML file instead; open it and print the same way.
- The report is always in light colours, and like the dashboard it carries only totals (no client names or MRNs).

## Hybrid comp rollout measures

| Measure | Definition |
| --- | --- |
| Direct labor % | Base pay x (1 + labor burden) / revenue. Base pay is all clinician pay in the report (visit pay plus non-visit pay: supervision, meetings, training, stipends, unbilled segments) less the paid-time-off lines, because the PTO burden rate stands in for them. |
| Total pay | Visit pay + non-visit pay, including overtime (the SLDR's Total Paid is regular plus overtime pay). Shown with OT % of pay in Clinician detail, Branch detail and Budget vs actual by office. Salary or guarantee top-ups paid outside the visit system, the actual incentive bonus and mileage are not in the SLDR. |
| Total comp (loaded) | Base pay x (1 + labor burden): total pay less the paid-time-off lines, plus the burden. |
| Labor burden | Set in Targets as % of base pay: taxes and benefits (default 15%), PTO (6%), holiday (1%), incentive bonus (3%), 25% in total. The report carries no holiday pay or incentive bonus, so those are added; its paid-time-off lines are taken out of base pay so PTO is not counted twice. |
| Loaded margin | Revenue minus base pay x (1 + burden). Used for the clinician watchlist, break-even gap and margin distribution, and drawn on the margin chart. Equals 1 minus Direct labor %. |
| Gross margin | Unchanged: revenue minus pay on counted visits (clinician level, direct wage). Shown as Direct margin in Clinician detail. The margin chart also shows clinician GM on all clinician pay. |
| Budget GM line | The FY2026 budget GP margin (Targets, default 36.5%). It is facility level and fully loaded, so it is drawn as its own reference line and never blended with clinician GM. |
| Overtime | OT hours over paid hours (visit plus non-visit hours). OT premium is the 0.5x portion of OT pay (OT pay / 3); margin drag is OT premium / revenue. Source: SLDR Overtime Hours and Overtime Pay. Salaried overtime paid outside the visit system is not in the SLDR. |
| Employment | Full Time, Part Time or PRN, from the SLDR Employee Status (latest week seen). Filter at the top and in each section. |
| Comp model | Salary, Per-Unit or PRN, from a roster CSV uploaded under Targets & settings (an employee name column plus a "Comp Model" column; the Paycom export once the field is coded). Names match regardless of "Last, First" order, case or middle initials. Untagged until a roster is loaded. |
| Productivity | Visits per week the clinician had a visit, against the band in Targets (default 22 to 26). Applies to Salary clinicians, or Full Time when no roster is loaded, with at least 4 active weeks; PRN and part-time are "Not held to band". |

Reports uploaded before this version carry no overtime or non-visit pay. Upload the latest SLDR again after deploying, so every week has them.

The headline on each KPI tile is the **last week in range**, with the change against the week before. The line under it covers the whole range.

**Week in progress.** The report date is the latest completed visit. A week ending after that date is still in progress and is left out by default, so a partial week never reads as a drop.

**Uneven history.** Colorado comes onto this report at full volume from the week ending 9/5/2026, and Arizona from June 2026. The page detects this from the data. Short views (4, 13 or 26 weeks) start after the move, and longer views show a warning with a one-click fix.

## Optional: require a key to save

As set up, anyone who can open the site can upload or change targets. To restrict saving, add an environment variable in Netlify (**Site configuration** > **Environment variables**) named `WRITE_KEY`, set to a passphrase, then redeploy. Viewing stays open. To save, people enter the key under **Targets & settings** > **Write key** (it's remembered in their browser).

The site itself is public to anyone with the link, and `data/baseline.json` holds clinician names and payer revenue. If the link might travel, turn on Netlify's site password protection, or keep the URL internal.

## Changing the dashboard

Edit `src/dashboard.html` (layout, charts) or `tools/sldr-core.cjs` (how the report is read), then run:

```bash
node tools/build.mjs
```

That writes `index.html`. Commit both files.

To refresh the built-in snapshot from a newer report (optional, since uploading on the page does the same job for everyone):

```bash
node tools/condense_sldr.mjs "path/to/CompiledReports_123.zip"
```

That writes `data/baseline.json`. Commit it.
