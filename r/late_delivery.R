# Repeats the delivery figures of the lab with separate code and asks what goes with lateness.
#
# Reads   reports/generated/<dataset>_deliveries.csv   written by: python -m intel_lab export
# Writes  reports/r/<dataset>_delivery.csv             read by the next export
#
# Result columns: data_sha256, kind, name, value, low, high.
#   kind "check"  a figure that Python also calculates. The export fails if they differ.
#   kind "odds"   how the odds of a late parcel change, all else equal, with a 95% interval.

SLOW_HANDOVER_DAYS <- 3
SHORT_PROMISE_DAYS <- 20
HOLIDAY_MONTHS <- c("11", "12")

dataset <- commandArgs(trailingOnly = TRUE)[1]
if (is.na(dataset)) stop("Name a dataset: Rscript r/late_delivery.R olist")

deliveries <- read.csv(file.path("reports/generated", paste0(dataset, "_deliveries.csv")))
deliveries$is_late <- deliveries$days_late > 0
reviewed <- subset(deliveries, !is.na(review_score))

checks <- c(
  orders = nrow(deliveries),
  late_share = mean(deliveries$is_late),
  median_days = median(deliveries$delivery_days),
  median_promised_days = median(deliveries$promised_days)
)

# The most common region is where most sellers are, so the others are further away.
home <- names(which.max(table(deliveries$region)))
factors <- with(deliveries, data.frame(
  is_late,
  slow_handover = handover_days > SLOW_HANDOVER_DAYS,
  other_region = region != home,
  short_promise = promised_days < SHORT_PROMISE_DAYS,
  holiday_season = substr(month_start, 6, 7) %in% HOLIDAY_MONTHS,
  costly_freight = freight_amount > median(freight_amount)
))
factors <- factors[complete.cases(factors), ]
model <- glm(is_late ~ ., family = binomial, data = factors)
estimates <- summary(model)$coefficients[-1, ]
margin <- qnorm(0.975) * estimates[, "Std. Error"]

results <- rbind(
  data.frame(kind = "check", name = names(checks), value = checks, low = NA, high = NA),
  data.frame(
    kind = "odds",
    name = sub("TRUE$", "", rownames(estimates)),
    value = exp(estimates[, "Estimate"]),
    low = exp(estimates[, "Estimate"] - margin),
    high = exp(estimates[, "Estimate"] + margin)
  )
)
results <- cbind(data_sha256 = deliveries$data_sha256[1], results)

dir.create("reports/r", showWarnings = FALSE, recursive = TRUE)
output <- file.path("reports/r", paste0(dataset, "_delivery.csv"))
write.csv(results, output, row.names = FALSE, na = "")
cat("Wrote", output, "\n")
print(results[, -1], row.names = FALSE, digits = 4)
