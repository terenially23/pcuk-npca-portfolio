# NPCA-style prostate cancer audit dashboard (portfolio demo) -- R + Shiny port.
#
# Same two views as ../dashboard/app.py (Python/Streamlit):
#   1. National inequalities: deprivation / ethnicity trends in stage at diagnosis and
#      treatment access (NHS England RCRD data).
#   2. Provider variation: risk-adjusted funnel plots of NPCA's own published
#      performance indicators, by trust / diagnosing SMDT -- the same purpose as
#      NPCA's real dashboard (https://rcs-ceu.shinyapps.io/NPCA/), rebuilt here in
#      the same framework (R + Shiny) from their public data tables.
#
# Run: shiny::runApp("dashboard-r-shiny")

library(shiny)
library(plotly)
library(dplyr)
library(DT)

source("load_data.R")
source("npca_data.R")

roll_mean3 <- function(x) {
  vapply(seq_along(x), function(i) mean(x[max(1, i - 2):i], na.rm = TRUE), numeric(1))
}

OUTCOME_CHOICES <- c(
  "Early-stage diagnosis (stage 1-2)",
  "Radical treatment: resection",
  "Radiotherapy",
  "Systemic anti-cancer therapy"
)

build_outcome_df <- function(outcome, breakdown) {
  if (outcome == "Early-stage diagnosis (stage 1-2)") {
    df <- build_early_stage(breakdown); n_col <- "early_stage_n"; d_col <- "diagnosed_n"
  } else {
    metric <- switch(outcome,
      "Radical treatment: resection"    = "Tumour resection proportion",
      "Radiotherapy"                    = "Radiotherapy proportion",
      "Systemic anti-cancer therapy"    = "Systemic anti-cancer therapy proportion"
    )
    df <- build_treatment(breakdown, metric); n_col <- "treated_n"; d_col <- "eligible_n"
  }
  list(df = df, n_col = n_col, d_col = d_col)
}

pi_labels <- setNames(
  vapply(names(PI_SHEETS), function(k) paste0(k, ": ", PI_SHEETS[[k]][["label"]]), character(1)),
  names(PI_SHEETS)
)

ui <- fluidPage(
  titlePanel("Prostate cancer care in England: an audit-style explorer (R + Shiny)"),
  tags$p(
    "Portfolio demo built on public NHS England / NPCA data — modelled on the National Prostate ",
    "Cancer Audit's own reporting (national inequalities + risk-adjusted provider variation). ",
    "Not an official NPCA/NATCAN product. R port of the ", tags$a(href = "../dashboard/", "Python/Streamlit version"), "."
  ),
  tabsetPanel(
    tabPanel(
      "National inequalities",
      br(),
      tags$p("Source: ", tags$a(href = "https://nhsd-ndrs.shinyapps.io/rcrd/", "NHS England NDRS Rapid Cancer Registration Data"),
             ", national monthly counts, England."),
      fluidRow(
        column(6, selectInput("outcome", "Outcome", choices = OUTCOME_CHOICES)),
        column(6, radioButtons("breakdown", "Breakdown", choices = c("Deprivation", "Ethnicity"), inline = TRUE))
      ),
      plotlyOutput("trend_plot", height = "450px"),
      h4("Most recent month"),
      DTOutput("latest_table"),
      tags$p(
        style = "margin-top: 1em;",
        "See ", tags$a(href = "https://github.com/terenially23/prostate-cancer-inequalities-analytics/blob/main/inequalities-analysis/RESULTS.md", "inequalities-analysis/RESULTS.md"),
        " for the regression models behind these trends, including why the ethnicity pattern needs ",
        "careful, age-confounding-aware interpretation rather than a face-value reading."
      )
    ),
    tabPanel(
      "Provider variation (funnel plots)",
      br(),
      tags$p(
        "Source: ", tags$a(href = "https://www.natcan.org.uk/wp-content/uploads/2025/10/NPCA-SotN-2025-Data-Tables.xlsx", "NPCA State of the Nation Report 2025 — Data Tables"),
        ". Each point is one hospital trust / diagnosing team; dashed lines are 95% and 99.8% control ",
        "limits around the national rate, following standard clinical-audit funnel-plot methodology."
      ),
      selectInput("pi_key", "Performance indicator", choices = setNames(names(pi_labels), pi_labels), width = "100%"),
      textOutput("pi_meta"),
      plotlyOutput("funnel_plot", height = "550px"),
      h4("Outlier providers (outside 99.8% control limit)"),
      DTOutput("outlier_table")
    )
  )
)

server <- function(input, output, session) {

  outcome_data <- reactive({
    d <- build_outcome_df(input$outcome, input$breakdown)
    df <- d$df
    if (input$breakdown == "Ethnicity") df <- df[df$group != "Unknown", ]

    order <- if (input$breakdown == "Deprivation") {
      c("1 - most deprived", "2", "3", "4", "5 - least deprived")
    } else {
      c("White", "Asian", "Black", "Mixed and Other")
    }
    df <- df[df$group %in% order, ]
    df$pct <- 100 * df[[d$n_col]] / df[[d$d_col]]
    df$group <- factor(df$group, levels = order, ordered = TRUE)
    df <- df[order(df$group, df$date), ]
    df <- df %>% group_by(group) %>% mutate(pct_3m = roll_mean3(pct)) %>% ungroup()
    df
  })

  output$trend_plot <- renderPlotly({
    df <- outcome_data()
    p <- plot_ly(df, x = ~date, y = ~pct_3m, color = ~group, type = "scatter", mode = "lines") %>%
      layout(
        title = paste0(input$outcome, " — 3-month rolling average, by ", tolower(input$breakdown)),
        xaxis = list(title = ""), yaxis = list(title = "%")
      )
    p
  })

  output$latest_table <- renderDT({
    df <- outcome_data()
    latest <- df[df$date == max(df$date), c("group", "pct")]
    latest <- latest[order(latest$group), ]
    colnames(latest) <- c(input$breakdown, "%")
    datatable(latest, rownames = FALSE, options = list(dom = "t", paging = FALSE))
  })

  `%||%` <- function(a, b) if (is.null(a)) b else a

  pi_data <- reactive({ load_pi(input$pi_key) })

  output$pi_meta <- renderText({
    m <- pi_data()$meta
    paste0(
      "Time period: ", m$time_period %||% "—", "   |   ",
      "Reporting level: ", m$reporting_level %||% "—", "   |   ",
      "Risk adjusted: ", m$risk_adjusted %||% "—"
    )
  })

  funnel_calc <- reactive({
    df <- pi_data()$df
    overall_rate <- sum(df$percentage / 100 * df$denominator) / sum(df$denominator)
    n_grid <- seq(min(df$denominator), max(df$denominator), length.out = 200)
    se95 <- sqrt(overall_rate * (1 - overall_rate) / n_grid)
    lo95 <- pmin(pmax((overall_rate - 1.96 * se95) * 100, 0), 100)
    hi95 <- pmin(pmax((overall_rate + 1.96 * se95) * 100, 0), 100)
    lo998 <- pmin(pmax((overall_rate - 3.09 * se95) * 100, 0), 100)
    hi998 <- pmin(pmax((overall_rate + 3.09 * se95) * 100, 0), 100)

    hi998_at <- approx(n_grid, hi998, xout = df$denominator, rule = 2)$y
    lo998_at <- approx(n_grid, lo998, xout = df$denominator, rule = 2)$y
    outside_998 <- df$percentage > hi998_at | df$percentage < lo998_at

    list(df = df, n_grid = n_grid, overall_rate = overall_rate,
         lo95 = lo95, hi95 = hi95, lo998 = lo998, hi998 = hi998, outside_998 = outside_998)
  })

  output$funnel_plot <- renderPlotly({
    f <- funnel_calc()
    df <- f$df
    within <- df[!f$outside_998, ]
    outside <- df[f$outside_998, ]

    plot_ly() %>%
      add_lines(x = f$n_grid, y = rep(f$overall_rate * 100, length(f$n_grid)),
                line = list(color = "grey", dash = "dot"), name = "National rate") %>%
      add_lines(x = f$n_grid, y = f$lo95, line = list(color = "orange", dash = "dash"), name = "95% limit") %>%
      add_lines(x = f$n_grid, y = f$hi95, line = list(color = "orange", dash = "dash"), showlegend = FALSE) %>%
      add_lines(x = f$n_grid, y = f$lo998, line = list(color = "red", dash = "dash"), name = "99.8% limit") %>%
      add_lines(x = f$n_grid, y = f$hi998, line = list(color = "red", dash = "dash"), showlegend = FALSE) %>%
      add_markers(data = within, x = ~denominator, y = ~percentage, marker = list(color = "steelblue"),
                  name = "Within limits", text = ~provider,
                  hovertemplate = "%{text}<br>n=%{x}, %{y:.1f}%<extra></extra>") %>%
      add_markers(data = outside, x = ~denominator, y = ~percentage,
                  marker = list(color = "crimson", size = 10, symbol = "diamond"),
                  name = "Outside 99.8% limit", text = ~provider,
                  hovertemplate = "%{text}<br>n=%{x}, %{y:.1f}%<extra></extra>") %>%
      layout(title = pi_labels[[input$pi_key]], xaxis = list(title = "Denominator (cases per provider)"),
             yaxis = list(title = "%"), height = 550)
  })

  output$outlier_table <- renderDT({
    f <- funnel_calc()
    out <- f$df[f$outside_998, c("provider", "denominator", "percentage")]
    out <- out[order(-out$percentage), ]
    datatable(out, rownames = FALSE, options = list(pageLength = 10))
  })
}

shinyApp(ui, server)
