# Load and reshape NHS England Rapid Cancer Registration Data (RCRD) for prostate cancer.
# R port of ../inequalities-analysis/01_load_data.py -- same source CSVs.
# Source: NDRS RCRD dashboard (https://nhsd-ndrs.shinyapps.io/rcrd/), England, Jan 2018 onwards.

library(dplyr)

DATA_DIR <- file.path(dirname(getwd()), "data")

load_metric <- function(path, breakdown, metric = NULL) {
  df <- read.csv(path, stringsAsFactors = FALSE, check.names = FALSE)
  df <- df[df$Breakdown == breakdown, , drop = FALSE]
  if (!is.null(metric)) df <- df[df$Metric == metric, , drop = FALSE]
  df$date <- as.Date(paste("01", df$Date), format = "%d %b %Y")
  df
}

build_early_stage <- function(breakdown) {
  df <- load_metric(file.path(DATA_DIR, "prostate_early_stage.csv"), breakdown)
  df <- df %>%
    rename(early_stage_n = Numerator, diagnosed_n = Denominator, early_stage_pct = Statistic, group = Demographic) %>%
    select(date, group, `Data completeness`, early_stage_n, diagnosed_n, early_stage_pct)
  df
}

build_treatment <- function(breakdown, metric) {
  df <- load_metric(file.path(DATA_DIR, "prostate_treatment.csv"), breakdown, metric)
  df <- df %>%
    rename(treated_n = Numerator, eligible_n = Denominator, treated_pct = Statistic, group = Demographic) %>%
    select(date, group, `Data completeness`, treated_n, eligible_n, treated_pct)
  df
}
