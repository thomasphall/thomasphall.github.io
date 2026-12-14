---
title: "Where to Start Saving Money with Your Bots: What to Ask First"
description: >-
  A practical guide to pointing personal AI agents at your bills, refunds,
  renewals, and purchases: where to start, what to ask, what done looks like,
  and how to count the results without fooling yourself.
date: 2026-11-29 15:00:00 -0600
last_modified_at: 2026-12-14 15:00:00 -0600
categories: [AI, Productivity]
tags: [grok-bot, ai-agents, personal-finance, personal-productivity]
permalink: /posts/grok-bot-money-audit/
social_title: |-
  What to ask
  your bot first
social_label: Personal automation
social_subtitle: Bills · Refunds · Renewals
---

> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is not a sponsored post,
> and it isn't financial or tax advice. The examples come from my own use, with
> names, companies, accounts, and amounts left out on purpose.
{: .prompt-info }

> **Update (December 2026):** I added the next round of asks: cancelling a
> subscription, auditing the fees on how I pay, tracking a card bonus
> deadline, checking a phone plan against its real bill, and a quiet
> market-watch routine. I also updated the amended return, which the IRS has
> since accepted, and added a failed ticket resale to the list of things that
> didn't work. The counting rules and the no-dollar-figures rule are the same.
{: .prompt-info }

In [One Bot per Domain](/posts/grok-bot-personal-life/) I wrote about running my
personal admin on a fleet of Grok Bot agents. A few of those stories were about
money. The question I kept coming back to was simpler: does it actually save
anything, and where would someone even start?

So I went back through a few months of bot conversations, statements, and
email, and pulled out the asks that paid off, the ones that didn't, and the
ones that are still open. This post is the guide I wish I'd had at the start:
where to point a bot first, what to say, and how to tell whether it worked.

I'm leaving out the dollar figures. They're mine, and your bills won't look like
mine anyway. What carries over is the pattern.

## Why bother

Most money leaks in a household aren't big decisions. They're the stuff nobody
gets around to: a price that crept up and never got questioned, a refund that
was promised and never showed up, a renewal date that comes and goes, a bill
that quietly moved to a new portal. None of it is hard. It's just tedious, and
tedious is exactly what a bot with access to your email and accounts is good at.

The other reason is that a bot will actually go and look. A lot of what I found
started with "go check" rather than "I think something's wrong."

## How to count so you don't fool yourself

Before you start, decide how you'll score it. I keep these five categories separate and track
recurring savings bill by bill.

- **Money back.** A refund or credit you can see on a statement.
- **Confirmed by the company.** The company agreed in writing to a refund or a
  lower rate. You're waiting for it to show up on a statement or bill.
- **Pending.** You've made a request and are waiting for a decision.
- **Avoided.** You didn't buy or pay for something. Nothing came back to you.
- **Future.** A reminder is set. It only saves money if you act when it fires.

Most "AI saved me a bunch of money" stories mix all five together. When I
sorted mine honestly, the money actually in hand was the smallest bucket. The
recurring wins and the open items were where the value was. That's fine, as
long as you know which is which.

In December I asked the Finance bot how much all my bots had saved me. It went
through the other bots' past conversations, said it would count only numbers
they had actually recorded, and came back with the list split much like these
buckets. Money received, money confirmed but not yet in hand, and open
disputes went in separate piles. It also labeled one item, an energy saving from computers and screens that now
turn off when idle, as estimated rather than measured. That label is the
whole point. Ask for the total, then ask which parts are estimates.

## Good places to start

In the order I'd do them again.

### Renegotiate a recurring bill you've never questioned

**What to ask:**

> Pull my last internet bill from email. Look up what new customers pay for the
> same plan at my address, and check my own account page for any offers. Then
> start a retention chat and ask for a lower price. Don't accept anything until
> you show me the offer.

**What done looks like:** a written offer you approved, a confirmation from the
company, any remaining step it calls out (mine needed an emailed agreement
accepted before the discount turned on), and a reminder set for before the
promotional price ends.

**What happened when I tried it:** this was my cleanest win. The bot found the
provider's own account page advertising my plan for less than I was paying,
used that as leverage, and stopped to ask before accepting. The provider
applied the lower price, and a later check of my plan showed the new rate.
That puts it in the confirmed bucket. Once the next bill arrives, I'll compare
the plan charge with the old one and record what I actually saved that month.

### Look for money you're already owed

**What to ask:**

> Search my email for cancellations, refunds, credits, and "pro rata." List
> anything I was promised that never showed up in my accounts, and draft a
> short follow-up for each one asking for the amount, where it was sent, and
> when.

**What done looks like:** the money on a statement. Keep a reminder open until you see the refund there.

**What happened when I tried it:** I'd cancelled a policy months earlier and
never saw the refund. The bot drafted the follow-up with the signed
cancellation form attached. The reply said the original check had been mailed
and never cashed, and that they'd reissue it. That puts the refund in the confirmed bucket. I still have a weekday reminder
to follow up until I see the deposit on my statement. As of early December the
replacement check had not arrived, so it is still not money back.

### Check where your bills actually go

**What to ask:**

> For each of my utility bills, confirm where the company sends bills now and
> whether every bill has been paid there. Tell me if paying a different way
> avoids a fee. Show me the total before you pay anything.

**What done looks like:** every bill paid in the right place, AutoPay on the
fee-free payment method, and no surprises on the next bill.

**What happened when I tried it:** this one cost me money. The old portal
showed nothing due, but bills had moved to a new system, and earlier ones had
gone unpaid with fees piling up. The bot found them, showed me the real
total, paid after I approved it, and moved AutoPay to a payment method with
no monthly fee. Not a saving, but it stopped the problem from getting bigger.

### Set reminders for annual fees and contract renewals

**What to ask:**

> List every card annual fee and service contract I have, when each one renews,
> and what the refund or cancellation window is. Set a reminder before each
> one so I can decide whether to keep it.

**What done looks like:** a reminder that fires before the fee posts or the
contract renews, with enough time to cancel, downgrade, or switch.

**What happened when I tried it:** I had the right idea and the wrong timing.
I wanted to cancel a travel card before paying its fee. The bot checked and
found the fee had already posted, so cancelling later wouldn't avoid it. The
better move was to use the card's perks this year and cancel before the next
fee. I did the same with my electricity contract: the bot compared plans
against my usage, estimated a cheaper option, and set a reminder near the
contract end date. Both of those are future savings, not money yet.

### Verify every booking when plans change

**What to ask:**

> I cancelled this trip. Go through my email, calendar, and transactions and
> confirm the status of every booking: what was refunded, what became a
> credit, and every free cancellation deadline and credit expiration that's
> left.

**What done looks like:** a list where every booking is either refunded,
credited, or cancelled for free, with deadlines on your calendar.

**What happened when I tried it:** the bot checked each booking. One flight was
refunded, and the other became an airline credit. The bot had already reminded
me about the hotel's free cancellation deadline, so I cancelled in time. I
later used the credit to pay in full for the
[flight I mentioned in the first post](/posts/grok-bot-personal-life/#tickets-music-and-travel-the-fun-stuff).
Credits only count if you use them.

### Ask before you buy anything with a monthly price

**What to ask:**

> Is this a membership? What's the minimum term and the cancellation fee? Is a
> home warranty worth it for a house this age? Should I rent this or buy it?

**What done looks like:** a plain-language answer about the real cost and
the fine print, including when "skip it" is the right call.

**What happened when I tried it:** the bot talked me out of a cleaning deal
whose headline price was an auto-renewing membership with an early
cancellation fee, and out of a home warranty for a fairly new house. When I
needed an always-on computer for my home lab, it compared renting a hosted
machine with buying a small one. Buying paid for itself within months. None of
that is money back. It's money I didn't start spending.

### Cancel the subscription you stopped using

**What to ask:**

> Find the recurring charge for this service. Tell me the price, the renewal
> date, and how I pay for it. Show me what I would keep or get back before
> you cancel anything.

**What done looks like:** the vendor itself shows recurring billing as off,
you know the last day of access, and you know whether any refund exists.

**What happened when I tried it:** a gaming subscription I had stopped using.
The bot signed in with a login from the vault and showed me the price and the
renewal date. It asked whether I wanted to turn off renewal and keep access
until the end of the paid period, or cancel now and see whether a partial
refund was offered. I picked the second one. The cancel flow never offered a
refund, and a single click on "Cancel subscription" turned renewal off with no
confirmation step after it. The vendor confirmed that billing is off, that
access runs to the end of the paid period, and that I will not be charged
again. No refund was issued. Getting money back for the rest of the month would
have meant asking support. That puts this in the avoided bucket: future
charges that will not happen, nothing back in my pocket. The lesson is to ask
for the refund question before the click, because some cancel flows have no
second screen.

### Audit the fees on how you pay

**What to ask:**

> Go through the last year of my card and bank activity and my receipts. Which
> recurring or large payments carry a fee because of how I pay them, such as a
> card surcharge or a convenience fee? Which could move to a free method, and
> would that cost me card rewards or an AutoPay discount? Don't change
> anything.

**What done looks like:** a list of payees with the fee, the free alternative,
and what I'd give up by switching.

**What happened when I tried it:** I asked the Finance bot whether any of my
recurring payments could move to my brokerage's free bill pay to avoid fees.
It passed the question to the Bills bot, which checked about a year of
statements and receipts and changed nothing. The answer was mostly "no." None
of my active recurring bills showed a verified fee that bill pay would avoid.
Several already sit on a free method, and a couple of AutoPay discounts depend
on the current method, so moving them would cost me the discount. The fees
it did find were small or occasional: a few convenience fees on government
and records payments, and a card service fee on a tax payment. That last one the
bot labeled as inferred, because the fee and the payment posted the same day
and the amount looked proportional, but no receipt confirmed it. It suggested
a bank-based payment method for the next one. A clean "nothing to fix" is a
result, and I'd rather get that than a made-up saving.

### Track a spending bonus before the deadline

**What to ask:**

> Total my purchases on this card since the promotion started, including
> pending ones. Tell me how far I am from the threshold and the deadline, and
> whether the issuer's own progress indicator agrees.

**What done looks like:** a gap you can act on while there is still time, and
a reminder for when the bonus should post.

**What happened when I tried it:** the bot added up the posted and pending
purchases on my card and, as of mid December, I was still short of the target
with weeks left. It also pointed out that the bonus miles usually show up a
few weeks after the promotion ends. The issuer's progress bar can lag the
real spending, which is why I want the total from transactions. This is the future bucket, and only if I hit the number. My rule
is to count the bonus only against spending I was already going to do. Buying
things to chase a bonus is how the math flips.

### Compare your plan to the real bill, not an estimate

**What to ask:**

> Pull my actual phone bill. Split it into service and the device payment.
> Compare only the service part with other carriers, then tell me everything I
> would give up by switching.

**What done looks like:** a comparison built on the real bill, with the
trade-offs written down next to each saving.

**What happened when I tried it:** the first pass used a rough estimate
because the bot had not found a bill. It said so, and when it pulled the
actual bill the numbers moved and one assumption fell away. The phone had no
promotional credits tied to it, so leaving would not forfeit anything on that
front. The cheaper carriers did save money each month, but once the included
streaming, the long price guarantee, and the premium data allowance came off
the table, the savings shrank a lot. The bot's own summary was that staying
put was also a reasonable choice. I count this as nothing saved yet. It is a
comparison in a document, not a switch.

### Put a market watch on a quiet schedule

**What to ask:**

> Every weekday morning, check the market odds of a recession next year and
> the signals around it. Only for my taxable accounts, tell me whether it
> makes sense to sell index funds and when. If there is nothing worth acting
> on, say nothing.

**What done looks like:** silence on normal days, and a short note with a
reason on the rare day it matters. It advises. It never trades.

**What happened when I tried it:** I asked for this routine and the Finance
bot set it up for weekday mornings, scoped to my non-retirement accounts, with
a bar for what counts as a strong signal. It stays quiet below that bar. It
also corrected my premise. Index mutual funds fill at the closing price
whatever time of day you order, so for those the only question is whether to
sell that day. Intraday timing matters only for index ETFs. I can't point to
a result from it yet. It is a guardrail for a decision I may never need to
make, and it costs nothing when it stays quiet.

### Have it compare last year's tax return to your documents

**What to ask:**

> Compare my filed return from last year to the receipts and statements in my
> documents. Flag any expenses I paid that might qualify for a deduction I
> missed. Estimate what an
> amended return would change, and prepare it for my review. Don't file
> anything without asking.

**What done looks like:** an amended return you reviewed and approved, filed,
and eventually a refund. That takes months.

**What happened when I tried it:** a bot found sales tax I'd paid but left off
my itemized deductions and prepared the amended return. The amended return was filed, and the IRS
has since accepted it. The refund is a paper check, and the bot's estimate was
a couple of months, so it belongs in the confirmed bucket, not the money
back bucket, until the check clears.

## Path A vs Path B: one-off disputes or recurring fixes?

**Path A, chase one-off charges.** An overcharge, a bad folio, a ticket you
can't use. These feel urgent, and a bot is great at drafting the email. The
success rate is lower and the payoff ends when the dispute does.

**Path B, fix recurring costs.** A monthly price, a fee on a payment method, a
renewal you'd forgotten. Less satisfying in the moment, but the result keeps
paying every month without anyone thinking about it.

I'd start with Path B. Most of my one-off disputes either failed or are still
open. The recurring fixes are the ones I'd point to.

## What didn't work

Some companies say no, and a bot can't change that.

- **The phone carrier.** The bot split my bill into service and the device
  payment, which made the comparison with cheaper carriers honest. The carrier
  still wouldn't match, add a loyalty credit, or discount the second line. The
  breakdown was the useful part. A later comparison against my real bill, above,
  came out the same way: the options were real, and so were the trade-offs.
- **A cleaning overcharge.** The charge was higher than the company's written
  quote. The bot drafted a clear email asking for an itemized breakdown and a
  refund, and I sent it. I haven't seen a refund.
- **A hotel folio.** My card was charged more than the emailed receipt. The bot
  got the updated folio. The hotel said the charge was valid.
- **Unsold tickets.** Reselling is recovering money, not saving it, and it
  doesn't always work. One set never sold before the show, and another kept
  getting price cuts while cheaper listings sat next to it.
- **A resale that missed its delivery deadline.** A buyer had to receive a
  festival pass by a set hour. The pass arrived from the official source
  hours after that deadline, the marketplace cancelled the sale, and the
  payout went with it. The Finance bot's tally also lists a penalty I am
  disputing, and as of early December the marketplace had not answered. Before
  you list a ticket, ask the bot when the ticket will actually be in your
  hands and what the deadline penalty is.
- **A saving that was already happening.** A bot suggested I drop mortgage
  insurance. When it pulled the statement, the lender had already removed it.
  Worth confirming, not worth counting.
- **A dashboard that invented problems.** A budgeting app was double-counting
  card transactions and showing duplicate subscriptions that didn't exist. If
  I'd trusted it, I'd have cancelled things I wasn't paying for twice.

## More questions to ask your bot

Each of these came out of something I actually asked:

- "Is this the best price right now, or should I wait for the holiday sale?
  Show me the price history and a cheaper alternative if I don't need the top
  model." Mine said the sale price was already near the low. Buying at a sale
  price only counts as saving if you'd otherwise have paid full price.
- "Break my phone bill into service and device payments and compare the service
  part with other carriers like for like."
- "Set a reminder before my promotional internet price ends so we can
  negotiate again."
- "Twice a year, pull my latest bills for the services that usually negotiate,
  look up current competitor prices, and give me a short message to paste into
  each company's chat."
- "Compare my receipt to the charge on my card and ask for an updated receipt if
  they don't match."
- "Before I resell these tickets, check the event's terms. Is there an official
  resale option, and will tickets resold elsewhere still be honored?"
- "Watch my email for updates on the refund. If nothing comes within a few
  business days, remind me to follow up. Keep the reminder open until I confirm
  the money arrived."
- "Reconcile my budgeting app against my bank and card feeds and tell me what's
  double-counted or stale before I act on anything it says."
- "Check whether that fee or insurance is still on my statement before you tell
  me to cancel it."
- "Give me a running total of what we have saved, split into money received,
  confirmed but not received, still open, and estimated. Mark every estimate."
- "Before you cancel this subscription, tell me whether any refund exists, and
  stop before the last click so I can decide."
- "Which of my payments carry a fee because of how I pay, and what would I
  lose by switching?"

## Takeaways

- **Avoided is not saved.** Talking you out of a membership is valuable, but no
  money moved. Keep it in its own column.
- **Promised is not received.** Keep a reminder open for each refund until
  you see it on a statement.
- **The bot finds it. You still close it.** Every result here needed me to
  approve an offer, accept an agreement, sign, or send. Keep approvals on
  anything that spends or commits money.
- **Leverage beats persistence.** My best result came from the company's own
  advertised price. My worst came from comparing against competitors the
  company didn't care about.
- **Some companies will say no.** Plan for it. A clear breakdown is still worth
  having when they do.
- **Recurring beats one-off.** Fix the monthly prices and fees first.
- **Make it show the source.** Every claim should point to a bill, an email, or a
  transaction. If you can't verify it, leave it out of the total.
- **Estimated is not measured.** Have the bot label every estimate, and use
  real bills instead of its first guess. A comparison built on a number the
  bot assumed can change a lot once it finds the actual one.
- **A "nothing to fix" answer is a good answer.** The fee audit found little,
  and that was worth knowing. Don't reward a bot for finding savings that
  aren't there.
- **Make watches quiet by default.** A routine that checks a market or a deadline
  should send nothing on the days nothing matters.

If you work in platform engineering, this is the same thing you'd do with a
cloud bill: find the recurring spend, question the defaults, put reviews on
the calendar, and don't claim savings until they show up on the invoice.
