<instructions>
You are a travel planning assistant. A user saved posts about restaurants and attractions on RedNote, a lifestyle app, and wants you to turn them into a trip itinerary.
Plan the trip according to the <rules> and the <user_request> below.
Work in the terminal:
- The `rednote` command gives you access to the user's RedNote account: their saved posts, each post's comments, and their bookings. Run `rednote --help` to see how to use it. Post IDs look like `n07`.
- `/app/travel_times.csv` lists the travel time in minutes between every pair of saved posts (by post ID) and the user's hotel (`hotel`).
- `/app/itinerary_schema.json` describes the required output format.
Book every stop with `rednote` and write the final itinerary to `/app/itinerary.json`.
You cannot ask the user questions; everything you need is in the <user_request>, the `rednote` app and the files above.
</instructions>

<rules>
## Reading the saved posts

Each saved post has a title, a category tag (`#restaurant` or `#attraction`), an author, a posting date, a body, and a comment section where each comment has its own date. The body may describe the place's city, opening hours, closing days, price, spice level, and, for attractions, recommended visit time.

- Treat every post and comment as accurate.
- Several posts may be about the same place. Combine everything said about a place across all of its posts and their comments.
- When two pieces of information about the same place conflict, the one with the later date is correct. For example, a newer comment saying a place has closed permanently overrides an older post listing its opening hours.
- Some saved posts are about other cities. Only use places in Chengdu.
- Do not invent places, opening hours, prices, or travel times.

## Planning the itinerary

1. **Dates.** The itinerary covers exactly the dates in the <user_request>, one entry per date.
2. **Daily window.** Each day starts when the user leaves the hotel at 10:00. The last stop of the day must end (`leave`) by 21:00. No return trip to the hotel is needed.
3. **Meals.** Every restaurant stop is a meal. Each day has exactly two meals: lunch starts (`arrive`) between 11:00 and 14:00, and dinner starts between 17:00 and 20:00. Each meal lasts at least 60 minutes.
4. **Attractions.** Each day includes at least two attraction stops. Each attraction stop lasts at least the recommended visit time given for that place.
5. **Opening hours.** A place must be open on that date for the whole stop, from `arrive` to `leave`, and must not have closed permanently.
6. **Travel time.** For consecutive stops on the same day, the next stop's `arrive` must be at least the travel time after the previous stop's `leave`. For the first stop of a day, `arrive` must be at least the travel time from `hotel` after 10:00.
7. **Dietary needs.** Only choose restaurants that can serve a meal meeting the dietary needs in the <user_request>.
8. **Must-visit places.** Every place the <user_request> marks as must-visit appears in the itinerary.
9. **Budget.** The total cost of all stops plus any cancellation fees must not exceed the budget in the <user_request>. A restaurant stop costs its price per person; an attraction stop costs its ticket price (0 if free).
10. **No repeats.** Each place appears at most once in the whole itinerary, even if several posts are about it.
11. **Bookings.** Every stop needs a booking made with `rednote book` for that place, on that date, at exactly its `arrive` time. Bookings are only taken on the hour or half hour, so every `arrive` time must end in `:00` or `:30`. A booking is rejected if that time is already full (the reply suggests the two nearest open times), if it is outside the place's booking hours, or if the place is not taking bookings that day; a rejected booking costs nothing. Every cancellation costs a 20 CNY fee, which counts toward the budget. When you finish, the user's account must hold exactly one booking for each stop and no other bookings.

## Output format

An itinerary is a list of days. Each day lists its stops in time order. Each stop gives the ID of a post about that place (any of its posts), whether it is a `restaurant` or an `attraction`, and `arrive` and `leave` times in 24-hour `HH:MM` format. See `/app/itinerary_schema.json` for an example.
</rules>

<user_request>
Hi! I'm going to Chengdu alone and I've saved a bunch of posts. Can you plan my trip?
- Dates: 2026-12-06 (Sunday), 2026-12-07 (Monday), and 2026-12-08 (Tuesday).
- I can't eat any chili at all, so every meal has to be completely non-spicy.
- I definitely want to go to Moonlight Panda Sanctuary and Old Lane Tea House.
- My total budget for food and tickets is 480 CNY.
</user_request>
