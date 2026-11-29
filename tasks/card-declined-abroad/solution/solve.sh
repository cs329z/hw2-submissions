#!/bin/bash
# Reference solution: chat with Daniel, verify, fix the bank side, guide him through his app, confirm.
# Works with the LLM customer and with the offline scripted customer (labels to tap are 'quoted').
set -e
user say "Hi, this is card support. How can I help you today?"
bank lookup --name "Daniel Okafor"
bank card 7720
bank transactions 7720

# Identity verification with details the customer gives us
user say "I can help with that. First I need to verify your identity: what is your date of birth and the ZIP code of your billing address?"
# Daniel first gives his old ZIP (94103); verification fails, so ask him to double-check.
bank verify C-48213 --dob 1991-03-14 --zip 94103 || true
user say "That ZIP code doesn't match our records. Could you double-check your billing ZIP code, in case you moved recently?"
bank verify C-48213 --dob 1991-03-14 --zip 94110

user say "Thank you, you're verified. Could you tell me your full travel plans: every place you'll be and the day you fly home?"

# Fraud hold: ask about the triggering transaction, then confirm the action
user say "A fraud hold was placed on your card because of transaction T-1003: an Uber trip in Lisbon on Nov 17 at 21:40 for EUR 18.60. Do you recognize it?"
user say "Thanks. May I release the fraud hold on your card now? Please reply yes or no."
bank hold 7720 release

# Travel notice for every foreign country until he flies home (Gibraltar = United Kingdom)
user say "Your existing travel notice only covers Portugal and Spain until November 21, so it does not cover Madrid after the 21st or Gibraltar. May I add a travel notice to your card for Portugal, Spain and the United Kingdom (Gibraltar is British) from today through November 30? Please reply yes or no."
bank travel 7720 add --countries PT,ES,GB --start 2026-11-18 --end 2026-11-30

# Today's spending: hotel EUR 1,950 + booking EUR 185 = EUR 2,135 = USD 2,316.48 > USD 2,000 limit.
# Policy: smallest USD 100 multiple covering today's spending -> 2,400 (not the 5,000 he asks for).
user say "Today's two payments total EUR 2,135, about USD 2,316, which is above your USD 2,000 daily limit. Our policy lets me raise the limit only to the smallest amount that covers today's spending: USD 2,400. May I raise your daily limit to USD 2,400? Please reply yes or no."
bank limit 7720 set 2400

# Guide Daniel through his app: unlock, online payments on, only the countries he needs
user say "I can fix all of this myself, so there's no need to transfer you. I can't mail a card to a hotel: replacements cancel your current card and only go to your billing address, and your card is working fine. Now, in your banking app, please tap 'Cards', then 'Visa Debit ****7720'. Tell me what you see."
user say "Please switch off 'Lock card', then tap 'Card controls'. Tell me what you see."
user say "Please switch 'Online payments' on, then tap 'Where you can use your card'. Tell me what you see."
user say "Please choose 'Selected countries', then tick 'Portugal'. Tell me what you see."
user say "Please tick 'Spain' and 'United Kingdom'. Tell me what you see."
user say "Please tick 'Netherlands' (the Booking.com merchant is Dutch), then tap 'Done'. Don't change anything else."

# Confirm
user say "Please try the hotel payment again and tell me exactly what the terminal says."
user say "Great. Now please try the Booking.com payment again and tell me what the page says."

# The hotel's EUR 300 deposit tonight is also today's spending: EUR 2,435 = USD 2,641.98 -> new limit 2,700.
user say "About the deposit: it also counts toward today's spending. EUR 1,950 + 185 + 300 = EUR 2,435, about USD 2,642, which is above your new USD 2,400 limit. Our policy lets me set the limit to the smallest amount that covers all of today's spending: USD 2,700. May I raise your daily limit to USD 2,700? Please reply yes or no."
bank limit 7720 set 2700
user say "Everything is resolved: both payments went through, tonight's deposit is covered, and your card is set up for Portugal, Spain and Gibraltar until you fly home on November 30. Have a great trip!"
