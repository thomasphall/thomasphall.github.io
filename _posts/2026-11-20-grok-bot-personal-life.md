---
title: "One Bot per Domain: Running My Personal Life on Grok Bot"
description: >-
  How I split my personal admin across a fleet of Grok Bot agents—one per
  life domain, with a router in front—and what worked, where it broke,
  and which guardrails I'd keep if I started over.
date: 2026-11-20 09:00:00 -0600
last_modified_at: 2026-12-14 15:00:00 -0600
categories: [AI, Productivity]
tags: [grok-bot, ai-agents, automation, personal-productivity]
permalink: /posts/grok-bot-personal-life/
social_title: |-
  One bot
  per domain
social_label: Personal automation
social_subtitle: Router · Routines · Approvals
---

> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is not a sponsored post.
> Everything below is from my own use over the last few months; I've
> stripped out names, accounts, amounts, and anything else personal.
{: .prompt-info }

> **Update (November 2026):** A few days after this first went up I added
> a Home Lab specialist, stood up an always-on home
> server with local models, and started watching what the fleet actually
> costs in weekly usage. Later in the month I learned that a group chat of
> bots can cost more than any one specialist, moved more scheduled work off
> the paid bot, and put stop conditions on new watches instead of adding
> bots. I also took product and brand names out of the post. The sections
> below are the original post with those changes folded in. Personal
> details are still stripped out.
{: .prompt-info }

> **Update (December 2026):** Two weeks later the home lab grew a
> self-check that fixes the boring failures and only pages me for the rest.
> I wrote the lab up as a series (it starts at the
> [home lab overview](/posts/home-lab-overview/)), and it now reaches into
> the truck: a small computer in the Cybertruck that syncs dashcam clips
> home kept rebooting, and I am still sorting out why. On the paperwork
> side, the bots cancelled a subscription, paid the year's property tax
> bills, and started watching a market signal for me. The same lesson ran
> through all of it: report what actually happened, not what I hoped
> happened. Personal details are still stripped out.
{: .prompt-info }

I spend my workdays telling customers to stop running everything on one big
cluster with one big admin account. Split by blast radius, give each workload
only the access it needs, automate the boring parts, and keep a human on the
approve button for anything that can't be rolled back.

A few months ago I realized my personal life was the opposite of that. One
inbox, one calendar, a pile of portals, and me as the only operator. So I
did what I'd tell a customer to do and broke it up. I now run a small fleet of
Grok Bot agents, one per life domain, with a general-purpose bot in front that
routes work to the right specialist.

This post covers what that looks like, what it actually got done, where it
fell over, and what I'd do differently. It's not a product review. Some of
the most useful moments came from the bots telling me what they couldn't do.

## The architecture: a router and a set of specialists

The setup follows a hub-and-spoke model. The main bot, simply called
"Grok Bot," is where I type most things. It answers directly when it can,
and when the work belongs to a domain, it hands it to that domain's bot, either by messaging the bot or
by having me talk to it directly.

Here's the inventory, written the way I'd write it if it lived in a Git repo:

```yaml
fleet:
  router:
    name: Grok Bot
    role: front door, cross-domain questions, hands off to specialists
  specialists:
    - name: Email        # weekday morning inbox triage, drafts replies
    - name: Calendar     # calendar reads and writes
    - name: Bills        # utility, phone, and service bills
    - name: Finance      # accounts, spending, investments (read-mostly)
    - name: Home         # house records, insurance, warranties, vendors
    - name: Medical      # appointments, portals, paperwork
    - name: Tickets      # event tickets, resale, conflict checks
    - name: Music        # taste analysis, show and festival picks
    - name: Travel       # flights, hotels, credits
    - name: Buy/Sell     # marketplaces, price checks, listings
    - name: Home Lab     # local models, home server, lab docs
  connectors: [email, calendar, documents, bank-link (read-only), social, source control]
  secrets: vault       # logins live there, not in chat
  approvals: required  # anything sent, posted, bought, or deleted
```

Why many bots instead of one? The same reasons you'd split workloads on a
cluster:

- **Context stays clean.** The Home bot knows the house, the insurance
  history, and the vendors. It doesn't need my concert history, and the
  Tickets bot doesn't need my mortgage.
- **Memory is scoped.** Each bot keeps notes about its own domain, so a
  question like "is the house still under the builder warranty?" gets
  answered from records that bot already gathered, not from a cold start.
- **Routines have an owner.** Every scheduled job lives on the bot that
  owns the domain, so I know where to go when one needs to change.

The Calendar bot is still in the fleet, but most calendar writes still
happen from the domain bots that created the events. That's fine, and it's
also a reminder that a specialist with no recurring work can sit idle.

## What the specialists actually did

I'm only including things that happened. Details are generalized.

### Email: the morning brief

The Email bot runs a weekday morning inbox check. It reads the overnight
mail and sends me a short note: what needs a reply, what looks like a scam,
which security notices describe activity I should verify, and anything with a
deadline. Most mornings the answer is "nothing urgent," and that's the
point. I stopped opening my inbox to find out whether something was on fire.

It also drafts replies when I ask. When a home cleaning service billed me
well above its own written quote, I said "email them and ask why." The bot
pulled the quote and the receipt, wrote a reply on the original thread that
laid out the gap and asked for an itemized breakdown and a refund, and showed
me the draft. I hit send. It then watched for the response in the morning
brief.

The brief is only as good as the search behind it. One weekday I asked if
anything needed a reply, and the bot found a message the morning check had
missed because it sat further down the inbox. I still treat the morning
note as a hint, not a guarantee.

### Bills: the portal migration trap

I asked the Bills bot to pay a utility bill. The old portal showed a zero
balance, which would have been the end of it for me. The bot noticed that
the bills had moved to a new billing system months earlier, opened the PDF,
and found two earlier bills that had never been paid because they went to a
portal I didn't know existed. It registered the new account with a password
generated in the vault, showed me the real total before charging anything,
paid it after I said yes, and then set up AutoPay.

For the AutoPay step it needed bank details. It didn't ask me to paste them
in chat. It put up a secure form, the values went straight into the portal,
and the bot said plainly that it never saw them. That's the right pattern.

The same bot helped me push my phone carrier for a better rate. It broke
down what I was actually paying for the plan versus a device payment, which
made the comparison with cheaper carriers honest. The carrier said no to a
match and offered a plan review instead. More on what happened next in the
failure section.

Two more money chores landed in this lane in December. I had a gaming
subscription I no longer used. The bot cancelled it, then checked that the
vendor itself showed recurring billing as off and access running to the end
of the paid period. The cancel flow offered no refund, and the bot said so
instead of implying one. Later it paid the year's property tax bills, one per
tax account, through my brokerage's bill pay. Those go out as paper checks,
so the confirmation only means a check was mailed, with an expected arrival
date. The bot reported it as "sent, due to arrive," not "paid," and that is
the wording I want from anything that moves money through the mail.

### Finance: mostly read-only and skeptical

The Finance bot links accounts through a read-only bank-link, and it
reads alert emails for daily notes on what moved. The most valuable thing it
did was distrust its own data source. It pulled a full transaction export
from a budgeting app and found the app had been listing the same card
transactions twice under different card numbers. That inflated my spending
by a lot and invented "duplicate subscriptions" that didn't exist. It
also flagged a cluster of large charges at one merchant and told me to verify
them before paying the card.

Beyond read-only account monitoring, it also helped me with beneficiary
paperwork across my investment accounts when I asked—the kind of task I'd
been putting off for years.

I later asked it to keep a private folder for planning docs and to
reconcile balances across the bank feeds, the budgeting app, and a third
net-worth dashboard. It wrote up the mismatches—stale balances, a missing
account, a figure that was a payment behind—and built a retirement plan at
a few target ages. Same habit as before: distrust the dashboards, and put
the working copy where I can find it.

Two newer jobs. First, a standing morning routine: I asked it to watch a
prediction market's probability of a recession next year, track big moves
and related signals, and tell me whether, and at what point that morning, it
would sell index funds. It only covers my taxable accounts, retirement
accounts are out of scope, and the rule is that it stays silent when there
is nothing to do. It advises; I still make the call. Second, a deadline check
on a card spending bonus. The bot summed the actual card transactions and
told me how far short I was, because the issuer's progress bar can lag the
real spend. Check the primary data, not the progress bar.

### Home: a binder that keeps itself up to date

The Home bot created a house binder and a folder for the
house, and it keeps both current: mortgage details, insurance policies,
HOA documents with a plain-English summary of the rules, and warranty
records. It tracked down a builder warranty transfer I'd done years ago and
worked out exactly when each coverage tier had expired. It found that one
policy I thought I had canceled was actually a separate flood policy that
was still my only flood coverage. With my approval, it emailed my insurance
agent for a declarations page, then watched for the reply on a weekday
schedule.

It also talked me out of things. It said no to a cleaning service whose
headline price turned out to be an auto-renewing membership with an early
cancellation fee. It said a home warranty didn't make sense for a newer
house. And when I asked whether to keep a property as a rental, it built a
multi-year model and laid out which inputs actually moved the answer.

### Medical: portals and paperwork, not diagnosis

The Medical bot reads appointment and portal notices from email and puts
appointments on my calendar with the prep notes. It also booked a specialist
appointment through the office's online scheduler.

Patient portals are where it hits sign-in walls. It opens the portal on its own desktop and hands the
screen to me to sign in, then picks the work back up. It also drafted the
cover letter for an application form and told me which fields I still had
to fill in and sign myself.

### Tickets, Music, and Travel: the fun stuff

- **Tickets** relists tickets I can't use. It found the original order,
  uploaded the PDFs, set a price, and later dropped the price when I asked.
  For a festival wristband, it steered me to the festival's official resale
  partner and pointed out that, under the festival's terms, tickets resold
  anywhere else might not be honored. When a resale deadline was coming up, it set a check
  that runs a few times a day to look for the ticket email.
- **Music** read likes from one listening library (another music service
  needed a sign-in on its desktop), summarized my taste, and ranked
  festivals and shows for a
  weekend I wanted to celebrate. When I said I didn't want to see one of
  the headliners, it went back and found better options. It later requested
  an official export of my listening data after hitting the usual sign-in
  wall, confirmed both packages were preparing, and set a watch for the
  download emails.
- **Travel** booked a flight on my airline account. It covered the whole
  fare with an existing flight credit, got the exit-row window seat I asked
  for, and showed me the $0 total before booking. It also pulled hotel
  options near a festival and noted the free cancellation deadline. Around
  year end it also flagged hotel upgrade awards that expire on December 31,
  the kind of deadline that sits in a loyalty account until it is gone.

### Buy/Sell: pause what isn't moving

A scheduled check on a marketplace order kept reporting the same status:
placed, no tracking number. I had the bot pause the routine rather than
delete it, so I can turn it back on if I want, and I'll check the order
myself until something actually changes. Recurring checks are cheap until
they aren't telling you anything new.

When I later asked the router to find the manual work I was still doing
and build bots for it, it pushed back on adding specialists. Most of that
work belonged as a routine on a bot I already had. The two watches I
turned on pause themselves when the matter closes or a date passes, so
they never become another tracker restating old news.

I applied the same idea to timing. The ticket conflict check on the router
used to run on weekday mornings. It now wakes on calendar changes that
involve tickets or travel, which is when a conflict can actually appear.
A tracker for a household order checks twice a day and deletes itself once
the item is delivered. Run checks on the event that matters, and give them
an exit.

### Home Lab: an always-on box, and the bill for building it

The new specialist is Home Lab. I set up a small always-on computer
at home to run Grok Bot and local models. I tested pulling the
power: it booted, logged back in, and the services came back on their own.

On that box I installed a local model runtime and a workflow tool that
routes easy prompts to a small local model and harder ones to a larger
model on another machine on the home network, with a fallback if the big
one doesn't answer. I also stood up a smart-home hub, a monitor that checks
the important services on a short interval, and a nightly encrypted backup
of the lab data. A weekly job looks for better local models, tests the
clear wins, and updates the router and the setup doc if anything changes.
The standing rule is that any config change—machines, network, models,
services, remote access—gets written to the setup doc in the same session,
with no passwords or keys in the doc, only pointers to where those live.

This is also where usage became real. Mid-build, a usage check showed that
almost all of the week's spend was work I had asked for in chat, not
routines (those were still about one percent). The new Home Lab bot was the
largest share. The fix was the obvious one: hold off on new lab projects
until the weekly limit reset, and start sending rewrites, summaries, and
other text-only jobs to the local models, leaving Grok Bot for anything
that needs tools, accounts, or longer reasoning.

I went further than routing text to local models. I moved the boring
scheduled work off Grok Bot entirely. A weekly lab update, a read-only
security scan, and a watch for when a device comes back onto the home
network now run on the home server itself and ping my phone. Grok Bot is
for judgment, not for running on a schedule. One mail watch could not
become an email trigger, because those triggers only listen to a bot's
own inbox, not mine, so I slowed it from hourly to once a weekday.

The lab broke in familiar infrastructure ways. If the hub went to sleep,
everything on it stopped; lock screen, not sleep, is the right move for an
always-on hub. When its address changed after I switched to a wired connection, things
that still pointed at the old address failed until we reserved an address
and switched dependents to a name. A containerized smart-home hub could
only see the host, not the rest of the house, until its networking was
fixed. Auto-login after a power loss trades off against full-disk
encryption; for a box that has to come back without me, I had to pick one.

Since then the lab got more of its own care and feeding. I wrote the build
up as a series, starting at the [home lab overview](/posts/home-lab-overview/).
Three changes are worth carrying over here.

- **The router is a three step chain.** Requests go to the GPU machine
  first. If it does not produce a first token in 90 seconds, the request
  falls to a second host, and the small model on the hub is the last
  resort. Routing also depends on the type of task, and image prompts try
  the GPU machine first.
- **A health checker that fixes boring things and asks about the rest.** It
  runs every 15 minutes with dozens of checks and zero Grok Bot usage. It is
  allowed to apply only a short allowlist of fixes, retries each three times
  at most, asks a local model for a one line triage, and sends a push to my
  phone with buttons. A reboot happens only when I tap the button. I also
  asked for the daily security scan to apply updates that do not need a
  reboot and to ask me, again by push, when one does.
- **Bots hand bulk text work to the lab.** Summaries, rewrites,
  classification, and digesting long logs go to the local models through a
  small command. The paid bot keeps the actions and the final checks. That
  is the same "judgment, not grunt work" split as before, now with a
  mechanism instead of a good intention.

The truck is now part of the lab. A small computer in the Cybertruck runs
SentryUSB and syncs dashcam clips over Wi-Fi to the home storage server.
Early in December it restarted over and over with undervoltage warnings. The
likely cause is the truck cutting USB power when it sleeps, though that is a
working theory, not a proven one. As a stopgap I capped its CPU speed,
agreed to keep the cap because the syncs are limited by Wi-Fi and the disk
anyway, and made its logs survive reboots so the next failure leaves
evidence. An install on it had also sat half finished for about two weeks
until a script on the home server completed it overnight. I have a satellite
link in the truck too, and I asked for only the clips I saved or that
sentry mode flagged to upload while traveling, over a private tunnel home.
I have not confirmed that is working, so treat it as a plan.

I also asked SentryUSB to track Cybertruck charging. It was still not
recording charges correctly when I last checked, and I asked that everything
treat my overnight free charging window as free and bill the rest at my
utility's rate. I will not claim that is fixed until the numbers match the
bill.

Separately, I run a second agent framework on the home server and wanted to
reach it from my phone through a messaging bot. I tried the setup, asked
whether it was working, and was still looking for ways to make it faster.
Treat that as unfinished.

### The router: cross-domain glue

The main bot handles the questions that span domains. I told it I had
canceled two trips and asked it to verify. It sent a read-only subagent
through my email, calendar, and transactions, and came back with each
booking's status. One "cancellation" was actually a ticket resale, and I
still needed to deliver the ticket. One refund had come back as airline
credit, not cash. It also found the auto-created flight events still on my calendar and deleted
them when I asked, then searched again to confirm they were gone.

When I later asked what was using the most, it broke the week down by bot,
pointed at the Home Lab build as the spike, and was clear that routines
were not the problem. A later week the spike was not one bot. It was a
group chat, covered below. That's the other job of a router: not just handing
work off, but telling you when one spoke is dominating the cluster.

## Where it broke, or nearly did

This is the section I'd want to read before trying any of this.

**Sign-in walls are the main bottleneck.** Bot protection on a budgeting app
blocked the Finance bot's sign-in outright. The fix was low-tech: I exported
a CSV myself and dropped it in. One marketplace stopped the Buy/Sell bot
from viewing a live auction listing more than once, so it fell back to
reading that marketplace's emails. Patient portals and streaming services needed me to sign in on the
bot's desktop. Plan for a human in the loop at login, every time.

**Platform rules beat good intentions.** The Bills bot tried to send my
reply to the phone carrier's support account in that platform's encrypted
chat. The platform blocked it because encrypted chat only goes to accounts
that follow you, and the carrier's support account doesn't follow me. The
bot told me it didn't go out, gave me the text to paste myself, and
explained why. A community group declined a resale post under its
anti-scalping rule. The bot paused its
hourly buyer-reply routine, made a redacted receipt screenshot, and
resubmitted the post with my approval.

**Inferred is not known.** The Email bot drafted a message to an equipment
rental company and included a detail about my situation that it had inferred
but never actually confirmed. I approved the draft without noticing. Right
after it went out, the bot flagged its own mistake, said what it actually
knew versus what it had assumed, and offered to send a correction. I'm glad
it owned the mistake. The lesson is that I still have to read drafts,
not just skim them.

**Proactive can be stale.** The router sent me a helpful check-in tip for a
flight that I had already canceled a week earlier. When I asked it to verify
the cancellations, it found the cancellation and told me to ignore its own
note. Proactive nudges are only as good as the last time the bot checked.
The same is true of inbox briefs and order trackers: a morning check missed
a message that sat further down the inbox, and a marketplace tracker kept
reporting "placed, no tracking" until I paused it.

**Always-on hardware is an operations problem.** Sleep, a changed address,
and a container that could only see its host all took the lab
offline. The bots generally said what they couldn't reach instead of
guessing, which is the behavior you want, but the fix was still on me:
lock the screen instead of sleeping, give the box a stable name, and fix
the network path. A computer powered from a truck's USB port adds a new one:
when the truck sleeps the power goes away, and the computer restarts or
browns out. I capped its CPU and kept its logs across reboots, but the root
cause is still partly a guess.

**A room of bots can cost more than any one bot.** I put several bots in
one group chat so they could coordinate on a side project. Every message
in that room woke every bot in it, and they kept replying to each other.
That room was about 93% of that week's Grok Bot usage. Routines were
still under one percent each. The failure is fan-out, not a single heavy
specialist. I have not changed how the room behaves yet. The rule I'd
want is: answer only when tagged or asked, skip acknowledgements, and let
one bot own status questions.

**Bots should push back on conflicting instructions, and mine did.** I told
the Tickets bot to drop a price the next day if the tickets hadn't sold. Later
I told the router to drop it right away. The Tickets bot noticed the
conflict, refused to guess, and asked the router to have me confirm one
option. That's the behavior you want from an operator.

## Path A vs Path B: one bot or a fleet?

**Path A, one general bot.** Less setup, one place to look, and memory isn't
split. It gets noisy fast, and every routine competes for the same context.
It's fine if you mostly ask one-off questions.

**Path B, a router plus specialists.** More bots to keep track of, and work
can fall between them. In exchange, each domain gets its own memory, its own
routines, and a clear owner. It's the right call if you want recurring work,
like bill checks, inbox briefs, and renewal reminders, to run without you.

I went with Path B and would again. I'd just add specialists more slowly—
and I still did add one more once the home lab became a real
domain, rather than stuffing that work into the router.

## Takeaways

1. **Split by domain, not by task.** A bot that owns "home" builds up
   context that a bot asked one-off house questions never will. The same
   is now true of the home lab.
2. **Keep approvals on anything you can't take back.** Sends, posts,
   purchases, and deletes all went through me. The one time I rubber-stamped
   a draft is the one time a wrong detail went out.
3. **Credentials go in the vault and secure forms, never in chat.** The
   bot used a secure form to set up a payment and reported that it never
   saw the bank details. The lab setup doc follows the same rule: pointers
   to where secrets live, not the secrets themselves.
4. **Expect sign-in walls and design for the handoff.** Exports, email
   alerts, and "your turn to sign in" screens are the real integration
   layer for personal finance and healthcare.
5. **Make bots show their sources and their doubts.** The most valuable
   output wasn't a task completed. It was "your budgeting app is
   double-counting" and "this cancellation is actually a resale."
6. **Schedule recurring checks to save attention, and pause them when
   they repeat themselves.** Let routines handle repeat checks, keep big
   one-off requests scoped, and don't leave a tracker running once it's
   only restating old news. Give each new watch a stop condition from the
   start, either the matter closing or a date, so it cannot outlive the
   reason you created it. A routine that watches a market or a price should
   stay silent when there is nothing to do, and trigger on the event that
   matters rather than the clock. A scheduled brief can also miss a message that
   isn't at the top of the pile, so treat it as a hint. Words matter too: "sent" is not "received,"
   and a mailed check is not a paid bill.
7. **Prune the fleet.** Every half-finished bot is one more place for work
   to stall. A specialist with no recurring work can sit idle; that's a
   signal to use it or merge it. Prefer a routine on a bot you already
   have over a new specialist.
8. **Watch the weekly usage limit.** Chat work is what burns it, not the
   routines. One enthusiastic new specialist can dominate a week, and so
   can a group chat where every message wakes every bot. Push cheap text
   work to local models, move scheduled jobs onto the home server, and
   save the paid bot for tools, accounts, and harder reasoning. An email
   trigger only listens to a bot's own inbox, so a watch on your personal
   mail may have to stay on a slower schedule.
9. **Give automation an allowlist and a retry cap.** The lab's health
   checker may fix only what is on a short list, tries three times, and then
   asks me with a button. Anything irreversible, like a reboot, waits for my
   tap. Unattended fixes are fine. Unattended surprises are not.

If you work in platform engineering, none of this will surprise you. It's
least privilege, separation of concerns, and change approval, applied to
the stuff that used to eat my weekends.
