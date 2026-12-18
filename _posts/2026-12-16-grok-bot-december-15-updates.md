---
title: "What's New in Grok Bot, December 15: From the Apple Watch to Team Bot Spend Caps"
description: >-
  A practitioner's read of Matt Palmer's December 15 Grok Bot roundup: Point
  and Chat, Pages comments, finance and shopping tools, phone calls, flight
  cancellations, and what Team Bot spend caps mean for admins.
date: 2026-12-16 14:00:00 -0600
categories: [AI, Productivity]
tags: [grok-bot, ai-agents, automation, personal-productivity]
permalink: /posts/grok-bot-december-15-updates/
youtube_short: "-9AO_yO8jvs"
social_title: |-
  What's new
  in Grok Bot
social_label: Grok Bot updates
social_subtitle: Watch · Point and Chat · Team Bots
---

> I work at Red Hat. This is my personal perspective, and it is not a
> sponsored post. This is a summary and commentary on someone else's video,
> not a hands-on review.
{: .prompt-info }

The Grok Bot team puts out a recurring roundup of what shipped, and Matt signs off this one with "I'll catch you next week."
The December 15 edition, ["What's new in Grok Bot - Dec 15,
2026"][video] by [Matt Palmer][channel], runs a little over eight minutes and
walks through 14 updates, filmed on the coast in Santa Barbara. It is a
highlight reel, not a manual, so it helps to read it next to the
[Grok Bot changelog][changelog]. Here is what it covers, plus
where I think the interesting parts are for people who run agents for
themselves or for a team.

## More places to talk to a bot

**Apple Watch.** Grok Bot now runs on the Apple Watch. Matt says you can pick
your favorite bots and interact with them "just like you would on your
desktop or on your phone" (about 0:15). It is a convenience feature, and I
would treat it that way. A watch is a good place to ask a question or kick
off a task, and a poor place to review anything with consequences, like a
purchase or a booking.

**Point and Chat.** On the desktop, you can point Grok Bot at any app on your
screen and ask about it. The video description lists the shortcuts as
Option+Space on Mac and Alt+Space on Windows. Matt's favorite use is learning
complex interfaces, such as Adobe Premiere Pro or audio tools, by asking
what a control does. His framing is the part I liked: "Grok Bot doesn't just
do work for you, it can help you learn" (about 1:18). That matches how I
think assistants earn their keep. Explaining the tool in front of you is
often worth more than doing the click for you.

**Reply ideas and Tesla voice.** On iPhone, suggested replies now appear
above the keyboard. Voice conversations with Grok Bot in a Tesla are
described as improved. Both are polish rather than new capability.

## Errands: restaurants, shopping, flights, and calls

**Dinner reservations.** Grok Bot can help book a restaurant once you give it
your favorites. Matt's suggestion is to pair that with routines or
event-based triggers, for example asking it to help book a table a week
before someone's birthday. That is a sensible pattern: the trigger does the
remembering, and you still decide.

**In-chat shopping cart.** You can add items to a cart while you chat, then
check out once. Matt's example is buying audio gear and mounting hardware
from several suppliers without repeating the checkout flow each time.

**Flights.** When booking flights, Grok Bot now shows bag and cancellation
fees in your local currency, and you can cancel a flight from Grok Bot.

**Phone calls.** Outbound phone calls are now supported in Canada and the UK.
Grok Bot also respects the US Do Not Call registry. Matt calls that "actually
an anti-feature" (about 6:38), because it means some numbers can't be
called, and notes that Grok Bot asks you to confirm calls.

The common thread is that the bot is getting closer to actions that cost
money or reach other people. My standing advice for any agent that books,
buys, calls, or cancels is the same one I give for automation in general:
keep a human approval on anything that is hard to undo, and check the
confirmation rather than trusting the bot's summary of it.

## Money, mail, and Pages

**Personal finance.** You can connect bank accounts, credit cards, and
investments so Grok Bot can look for trends, point out bills, and help
cancel subscriptions. Matt suggests visualizing that data in Pages. I wrote
about this kind of work in [my money audit guide](/posts/grok-bot-money-audit/),
and the habit I'd keep is making the bot separate what it measured from
what it estimated.

**One-card inbox cleanup.** A single card handles unsubscribing from
promotional email, pitched as a path toward inbox zero.

**Pages 2.0.** The video's chapter list calls this Pages 2.0, and Matt calls it a "massive facelift" (about 2:31). You
can leave comments inside a Page to change specific sections, and Pages can
pull in live data from your connected apps. Matt also mentions that Grok Bot
added "something like 160 new connections" (about 3:00). That number is his
rough estimate in the video, not a figure I verified.

**Connectors.** Expo and Orion Sleep now have official connectors.

**X livestreams.** From Grok Bot you can moderate live chat, get details
about a stream, and change the livestream title.

## Team Bots: the part admins should read

The last segment is short, but for anyone managing a team it is the most
important one. Team Bot ownership can be handed off when someone changes
teams. Admins get per-bot usage visibility, so they can see what bots cost
and set spend caps on them. Search for Team Bots was also improved.

This is the same governance story I deal with on platforms at work. Shared
automation needs an owner who is still around, a way to see what it
consumes, and a ceiling so one runaway job doesn't eat the budget.

## What the changelog adds

The video is a roundup, and several of these items appear in the
[changelog][changelog] on earlier dates. Pages comments and live data from
connected apps are listed under version 1.7.0 on December 3. The Do Not Call
check, Team Bot ownership transfer, and the one-card inbox cleanup are listed
under 1.10.0 on December 9. Point and Chat on macOS is listed under 1.11.1 on
December 11. So read the video as a weekly summary rather than a list of
things that all shipped on December 15. I did not find Apple Watch, Expo,
Orion Sleep, X livestreams, or Canada and UK calling in the changelog text I
pulled on December 16, so for those the video and its description are my
source.

## Takeaways

1. **Judge agents by the approvals around them.** Bookings, carts, calls,
   and cancellations are useful because they finish the job, and risky for
   the same reason. Know what asks for your confirmation.
2. **Use triggers for remembering, not deciding.** A routine that nudges
   you a week before a birthday is a good design. A routine that books
   without you is a different risk.
3. **Point and explain is underrated.** An assistant that teaches you the
   app you are already in saves the context switch of searching for docs.
4. **For teams, start with ownership and spend caps.** Visibility per bot
   and a handoff path matter more than any single feature on this list.

I cover how I split my own personal admin across bots in [One Bot per
Domain](/posts/grok-bot-personal-life/).

*Views expressed here are my own and do not necessarily represent Red Hat.*

## Sources

- Matt Palmer, [What's new in Grok Bot - Dec 15, 2026][video] (YouTube)
- [Grok Bot changelog][changelog]

[video]: https://youtu.be/0N6SpnVPwqI
[channel]: https://www.youtube.com/@mattpalmer
[changelog]: https://grok.com/product/bot/changelog
