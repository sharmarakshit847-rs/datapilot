# DataPilot

**An offline sales investigation agent that shows its work.** Ask why sales changed, compare two months, rank groups or scan a time series for outliers. A small classifier identifies the task. A bounded agent then chooses and checks its next action using the observed data.

[Download the project](https://github.com/sharmarakshit847-rs/datapilot/archive/refs/heads/main.zip) · [Source](index.html) · [Tests](tests.mjs) · [MIT license](LICENSE)

## Run in a browser

1. Download and extract the ZIP. Open **index.html** in a modern browser.
2. The built-in example runs immediately. Read **Agent steps** alongside the chart.
3. Try **Rank region**, **Find unusual months** and **Compare totals**. Use **Save report** for a plain-text record.
4. Choose **Open CSV** to work with another dataset. The app processes the file in memory. Reload to return to the synthetic demo.

No install, network connection, server, account or API key is required. The classifier, data, styles and chart renderer are all in the HTML file. The app makes no network requests and uses no persistent browser storage.

## A two-minute demo

The demo has 288 fictional observations across 12 months, four regions, three product lines and two sales channels. All values use the same unit.

| Ask | What to look for |
| --- | --- |
| Why did sales change? | November to December sales fell from 131,800 to 110,200, a 16.4% drop. North contributed −21,600. Within North, Audio contributed −18,000. |
| Rank products | Cameras led December with 39,040. |
| Find unusual months | July is flagged across the full series. |
| Compare totals | Only the period totals and their difference are needed. The agent skips segmentation. |

**Try changing the evidence.** Select June and July, then click **Why did sales change?** The two channels gained equal amounts. The agent stops instead of drilling into one arbitrarily. Switch back to November and December to see the additional product investigation.

### Why 90.9% and not 100%?

North lost 21,600 and East lost 2,160. South and West together gained 2,160. North therefore accounts for 21,600 / 23,760 = **90.9% of gross regional losses**. Gains partly offset those losses, giving a net decline of 21,600. Audio is a subset of North. Adding its loss to North's would double count it.

## Input

UTF-8, comma-separated values. Use whole calendar months, one currency, numeric sales without currency signs or thousands separators, and an optional set of categorical columns.

```csv
month,region,product,sales
2026-01,East,Audio,200
2026-01,West,Audio,150
2026-02,East,Audio,120
2026-02,West,Audio,170
```

The required fields are `month` (YYYY-MM) and `sales` (up to two decimal places). Other columns are labels. Use 2–120 observed months, a file up to 2 MB, 20,000 data rows and 12 columns. Each row contributes once. Remove duplicates and subtotals before importing. The app warns about missing periods and unmatched groups. It cannot detect every partial month.

## How the agent works

| Stage | Implementation |
| --- | --- |
| Read | `csvRows` and `readData` validate the schema and turn money into integer minor units. |
| Route | `train` fits a multinomial Naive Bayes classifier on 24 hand-written examples in four classes. It uses add-one smoothing, discards unknown words and abstains on weak score margins. |
| Plan | `investigate` stores the objective, current subset, remaining dimensions and prior results. A rule-based policy chooses a tool, observes the output and either changes the subset, stops or requests a clearer task. |
| Analyze | `split` compares eligible dimensions with 2–40 labels. It scores the largest share of gross movement in the net direction. A requested dimension takes priority. The agent can re-run on the leading group if coverage is complete, changes differ and the share reaches 45%. |
| Check | `verify` reconciles grouped row counts, both subtotals and deltas. A final pass rechecks period totals directly against the input. Failure blocks the report. |

The outlier tool uses the median and median absolute deviation (MAD) across all observed months. It flags absolute modified z-scores above 3.5, requires five observations and abstains when MAD is zero.

## Scope and limitations

- The ML model routes short English questions. This is a bounded tool-using agent with deterministic follow-up rules. It does not use a chat model, generate code, run SQL or call external services.
- Use the selectors for dates and ask about one grouping column at a time. Free-form filters, forecasts and arbitrary metrics are outside the supported tasks. Check the displayed route before interpreting a result. A small vocabulary can misroute unfamiliar requests.
- The 45% threshold is a configurable design choice in the source. Concentration can favor dimensions with fewer labels. The results show contributions, not causality. The outlier tool ignores seasonality.
- Automated checks exercise specific behaviors on synthetic fixtures. They do not estimate accuracy on real business questions.

## Testing

If Node.js 22+ is already available, run `node --test tests.mjs` in the repository directory. The suite loads the same engine embedded in the app. It covers routing, alternate investigation paths, ambiguous input, missing groups, rankings, decimal arithmetic, CSV validation and deliberately corrupted totals. Node is optional for the browser demo.

## Interview explanation

“I separated intent classification from numerical reasoning. A small model picks the task. The agent runs a tool, inspects the result and decides whether a second investigation is justified. The model never writes the numbers in the report. I use integer arithmetic and recheck each breakdown against its source rows.”

A next experiment would compare the routing model with a keyword baseline on unseen questions and measure both incorrect routes and abstentions.
