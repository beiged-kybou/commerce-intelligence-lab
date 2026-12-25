# Findings

Two real businesses, looked at separately: a British gift shop and a Brazilian marketplace.

# Online Retail II

For the owner of the shop behind *Online Retail II*, a British online gift shop with many wholesale
buyers. Orders from 1 December 2009 to 9 December 2011.

**In short:** net sales were £18.9M from 39,516 orders. The shop depends on a small group of loyal
buyers and on the months before Christmas. The most promising step is to win back 286 regular
customers who stopped ordering.

## What to do

### 1. Contact the 286 customers who are slipping away

They ordered six times (median) and spent £1,720 each, but their last order was about 324 days ago.
They are 5% of known customers and brought 6% of sales.

*Try it as an experiment:* contact a random half and compare both halves after eight weeks. Without
the comparison, nobody can tell who would have come back anyway.

### 2. Look after the best customers personally

1,395 customers, 24% of those known, bring 70% of sales. Losing a few of them hurts more than any
campaign can repair.

### 3. Check the stock history of the Regency Cakestand

It is the best seller, yet its sales fell from £72K to £35K between September to November 2010 and
the same months of 2011. If it was out of stock, that is a buying problem. If not, demand moved on.
The data has no stock levels, so it cannot say which.

### 4. Show matching sets together

When an order has the rarer of the two Poppy's Playhouse rooms, 79% also have the other: 42 times more often than
chance. The same holds for candle and cup sets. Suggest the partner on the product page. This shows
a habit, not proof that a suggestion sells more.

### 5. Plan with the simple forecast

| 28 days ahead, 8 replays | Sales missed | Orders missed |
| --- | --- | --- |
| Same as last week | 39.5% | 25.5% |
| **Average of the last four weeks, by weekday** | 33.5% | 23.0% |
| Exponential smoothing | 33.5% | 23.1% |
| Seasonal ARIMA | 32.5% | 24.0% |

Use the simple average for both. ARIMA is one point ahead for sales, but that lead is not reliable:
the same test on another computer gave 33.5%. Expect a typical day to be off by a quarter to a third, and plan staff with the range, not
the line.

## What to keep in mind

- **Two orders distort gross sales.** Orders of £168,470 and £77,184 were each cancelled on the same
  day. They make up a third of all returns. Net sales are not affected.
- **Some buyers are unknown.** 22% of lines, with 14% of sales, name no customer. Customer figures
  leave them out.
- **The first month is mixed.** Customers "new" in December 2009 include older ones, because
  earlier orders are missing.
- **Holidays surprise the forecast.** The shop closes around Christmas, and the models do not know.
- **Clustering sees only two groups:** frequent and occasional buyers. The six named groups are
  useful working rules, not natural divisions.
- **Nothing here proves a cause.** The data has no price tests, promotions, costs or visits, so it
  says nothing about profit or advertising.

# Olist

For the operations and marketing teams of a Brazilian marketplace. Orders from 5 January 2017 to
21 August 2018.

**In short:** 97,222 orders brought in R$13.4M, but only 3% of the buyers came back. Most parcels
are far earlier than promised. When one is late, the review collapses.

## What to do

### 1. Watch the hours before the carrier has the parcel

7% of parcels arrive late. When sellers need more than three days to hand a parcel over, the odds of
a late arrival are 2.3 times higher, with destination, season, freight and promise held equal. This
is the part that sellers control. *Try it:* remind a random half of the sellers after two days and
compare.

### 2. Warn buyers before a parcel is late

| Arrival | Gave 1 or 2 stars |
| --- | --- |
| On time | 10% |
| 1 to 3 days late | 32% |
| 4 to 7 days late | 68% |
| More than a week late | 79% |

### 3. Prepare for the two bad periods

12% of the parcels ordered in November 2017 were late, and 19% in March 2018. Black Friday, 24
November 2017, sold seven times as much as a usual Friday.

### 4. Look again at email and social media

3% of the leads from email and 6% from social media agreed to sell, against 12% from paid and
organic search. The ranges do not overlap, so this is hardly luck. The costs are unknown, so this
is a reason to look, not to cut.

### 5. Help new sellers to their first sale

Of 842 businesses that agreed to sell, 45% sold something before the data ends.

## What to keep in mind

- **Late and unhappy go together.** That is not proof that lateness alone lowers the score.
- **Leads are sellers, not buyers.** 14% of them have no recorded source, and that group did best.
- **The forecast misses 19% of sales** 28 days ahead, against 21% for "same as last week".
