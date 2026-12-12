# DataPilot

Sales fell by 180. Why would the largest regional loss be 200?

That question is the starting point for this small Python project. DataPilot compares two months, checks which groups moved in the same direction as the total, then decides whether to take a closer look. It prints the evidence for each step.

## Run the example

[Download the ZIP](https://github.com/sharmarakshit847-rs/datapilot/archive/refs/heads/main.zip), extract it and open a terminal in the folder containing `datapilot.py`. Use Python 3.10 or newer. On Windows you can replace `python` with `py`.

```sh
python datapilot.py --demo
python datapilot.py --ask "Rank products"
python datapilot.py --ask "Find outliers"
python datapilot.py --demo --report july-august.html
```

Run `python datapilot.py` for an interactive prompt. Press Enter on a blank line to quit. The report opens in a browser and contains no scripts. Choose a fresh filename each time.

Everything runs locally using Python's standard library. No account, model download, API key or package installation is needed.

## Check the result by hand

The built-in data is fictional. The last two months break down as follows.

| Region | Product | July | August | Change |
| --- | --- | ---: | ---: | ---: |
| North | Audio | 400 | 220 | -180 |
| North | Displays | 200 | 180 | -20 |
| South | Audio | 200 | 240 | +40 |
| South | Displays | 200 | 180 | -20 |
| Total | | 1,000 | 820 | -180 |

North lost 200. South gained 20, partly offsetting the loss. North accounts for all gross regional losses. Grouping by product instead, Audio lost 140 out of 180, or 77.8%. The agent chooses the more concentrated split, region, and examines North. There, Audio accounts for 180 of the 200 lost.

These are different views of the same transactions. Adding the regional and product losses together would count them twice. The numbers can locate a decline but cannot tell us whether a promotion ended or an item went out of stock.

## Bring a CSV

Use UTF-8 and plain decimal amounts in a single currency. The only required columns are `month` and `sales`. Extra columns are group labels. Use comparable, complete months and remove duplicate records or subtotal rows before running.

```csv
month,sales,region
2026-07,23.50,North
2026-07,40,South
2026-08,18,North
2026-08,42,South
```

```sh
python datapilot.py --csv sales.csv --ask "Why did sales change?" --start 2026-07 --end 2026-08
```

The default comparison uses the last two observed months. Missing months are not filled in. Use the date flags for periods. For ranking, name a simple grouping column or the first grouping is used. Group names in a driver question do not act as filters. The outlier check always uses the full series.

## Design choices

- `classify` fits four word-frequency tables from 24 short examples. Multinomial Naive Bayes uses add-one smoothing and equal priors. A log-score margin below 0.25 triggers a request to rephrase. Unfamiliar questions can still be misclassified. Check the task printed at the top.
- `investigate` is a bounded decision loop. Each split must reconcile with the net change in integer cents. For a decline, the score is the largest loss divided by the sum of all losses. For a rise, it uses gains. It considers columns with 2–40 groups and breaks equal column scores in header order.
- A unique leader with at least 45% of gross movement and matching labels in both months can trigger one follow-up. The cutoff is a heuristic. Fewer groups can make a dimension look more concentrated. Missing groups count as zero and incomplete coverage on the winning split stops the search.
- `unusual` flags absolute modified z-scores above 3.5 using the median absolute deviation. It needs five observations and stops if the deviation is zero. This simple screen ignores seasonality.

## Tests

Run `python -m unittest -v`. The tests cover changes of focus, partial group coverage, malformed CSV, ties, zero baselines, report escaping and corrupted totals. Passing these tests does not measure accuracy on unseen questions.

[Python source](datapilot.py) · [Tests](test_datapilot.py) · [MIT license](LICENSE)
