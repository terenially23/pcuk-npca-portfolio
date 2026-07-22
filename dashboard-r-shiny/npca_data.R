# Parse NPCA State of the Nation 2025 Data Tables (trust/cancer-alliance/SMDT level
# performance indicators) into tidy data frames for the dashboard.
#
# R port of ../dashboard/npca_data.py -- same source workbook, same sheet layout.
# Source: https://www.natcan.org.uk/wp-content/uploads/2025/10/NPCA-SotN-2025-Data-Tables.xlsx

library(openxlsx)
library(dplyr)

XLSX_PATH <- file.path(dirname(getwd()), "data", "NPCA-SotN-2025-Data-Tables.xlsx")

PI_SHEETS <- list(
  PI1     = c(sheet = "PI1_M1_SMDT_Results_ENG",        label = "Proportion of men diagnosed with metastatic disease"),
  PI2     = c(sheet = "PI2_Over_SMDT_Results_ENG",       label = "Proportion of low-risk men undergoing radical treatment (overtreatment)"),
  PI3     = c(sheet = "PI3_Under_SMDT_Results_ENG",      label = "Proportion of high-risk men not receiving radical treatment (undertreatment)"),
  PI4_u75 = c(sheet = "PI4_SACT_Under75_Results_ENG",    label = "Systemic treatment intensification within 12 months, under 75"),
  PI4_o75 = c(sheet = "PI4_SACT_Over75_Results_ENG",     label = "Systemic treatment intensification within 12 months, 75+"),
  PI5     = c(sheet = "PI5_90-day_Trust_Results_ENG",    label = "Emergency readmission within 90 days of radical prostatectomy"),
  PI6     = c(sheet = "PI6_RP_comp_Trust_Results_ENG",   label = "GU complication within 2 years of radical prostatectomy"),
  PI7     = c(sheet = "PI7_RT_GIcomp_Trust_Results_ENG", label = "GI complication within 2 years of radical radiotherapy"),
  PI8     = c(sheet = "PI8_RT_GUcomp_Trust_Results_ENG", label = "GU complication within 2 years of radical radiotherapy")
)

.find_header_row <- function(raw, max_scan = 15) {
  for (r in seq_len(min(max_scan, nrow(raw)))) {
    row_vals <- as.character(unlist(raw[r, ]))
    if (any(grepl("Denominator", row_vals, fixed = TRUE))) return(r)
  }
  stop("Could not locate header row (no cell containing 'Denominator' in first ", max_scan, " rows)")
}

.read_metadata <- function(raw, header_row) {
  # Scans column B, from row 1 up to (but not including) the header row -- the
  # metadata block length/position varies slightly by sheet, so this is found
  # dynamically rather than assuming a fixed row range.
  meta <- list()
  for (r in seq_len(header_row - 1)) {
    text <- raw[r, 2]
    if (is.na(text) || !nzchar(text)) next
    if (startsWith(text, "Performance indicator")) meta$indicator <- trimws(sub("^[^:]*:", "", text))
    else if (startsWith(text, "Time period"))       meta$time_period <- trimws(sub("^[^:]*:", "", text))
    else if (startsWith(text, "Reporting level"))    meta$reporting_level <- trimws(sub("^[^:]*:", "", text))
    else if (startsWith(text, "Risk adjusted"))      meta$risk_adjusted <- trimws(sub("^[^:]*:", "", text))
  }
  meta
}

#' Load one performance-indicator sheet as a tidy data frame.
#' @param pi_key one of names(PI_SHEETS), e.g. "PI1"
#' @return list(df = tidy data.frame with columns provider/trust_code/cancer_alliance/denominator/percentage, meta = list)
load_pi <- function(pi_key) {
  spec <- PI_SHEETS[[pi_key]]
  sheet_name <- spec[["sheet"]]
  label <- spec[["label"]]

  raw <- openxlsx::read.xlsx(XLSX_PATH, sheet = sheet_name, colNames = FALSE,
                              skipEmptyRows = FALSE, skipEmptyCols = FALSE)
  header_row <- .find_header_row(raw)
  meta <- .read_metadata(raw, header_row)
  meta$label <- label

  header_cells <- raw[header_row, -1]
  header <- header_cells[!is.na(header_cells)]
  n_cols <- length(header)

  body <- raw[(header_row + 1):nrow(raw), 2:(1 + n_cols), drop = FALSE]
  colnames(body) <- as.character(unlist(header))
  body <- body[!is.na(body[[1]]), , drop = FALSE]

  rename_map <- c()
  for (cn in colnames(body)) {
    if (startsWith(cn, "Trust Name") || startsWith(cn, "Specialist Multidisciplinary Team Name")) rename_map[cn] <- "provider"
    else if (startsWith(cn, "Trust Code")) rename_map[cn] <- "trust_code"
    else if (startsWith(cn, "Cancer Alliance Name")) rename_map[cn] <- "cancer_alliance"
    else if (startsWith(cn, "Denominator")) rename_map[cn] <- "denominator"
    else if (startsWith(cn, "Adjusted percentage") || startsWith(cn, "Unadjusted percentage")) rename_map[cn] <- "percentage"
  }
  for (old in names(rename_map)) colnames(body)[colnames(body) == old] <- rename_map[[old]]

  body$percentage <- suppressWarnings(as.numeric(body$percentage))
  body$denominator <- suppressWarnings(as.numeric(body$denominator))
  body <- body[!is.na(body$percentage) & !is.na(body$denominator) & body$denominator > 0, ]

  list(df = body, meta = meta)
}
