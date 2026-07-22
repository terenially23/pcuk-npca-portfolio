# Dashboard (R + Shiny)

R + Shiny port of [`../dashboard/app.py`](../dashboard/app.py) — same two views
(national inequality trends, risk-adjusted funnel plots of provider variation),
same public data sources, same funnel-plot control-limit methodology. Built to
match the framework NPCA's own real dashboard uses ([rcs-ceu.shinyapps.io/NPCA](https://rcs-ceu.shinyapps.io/NPCA/)).

## Run locally

```r
install.packages(c("shiny", "plotly", "DT", "dplyr", "openxlsx", "rsconnect"))
shiny::runApp(".")
```

## Deploy to shinyapps.io

```r
rsconnect::setAccountInfo(name = "<your-shinyapps-account>",
                           token = "<token>", secret = "<secret>")
rsconnect::deployApp(appDir = ".", appName = "npca-prostate-dashboard")
```

(Account/token/secret come from your own [shinyapps.io](https://www.shinyapps.io/) dashboard — not committed here.)

## Files

- `app.R` — Shiny UI + server
- `load_data.R` — R port of `../inequalities-analysis/01_load_data.py`
- `npca_data.R` — R port of `../dashboard/npca_data.py` (NPCA performance-indicator workbook parser)
