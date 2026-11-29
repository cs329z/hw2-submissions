"""Generate the environment data and the verifier's ground truth for rednote-trip-planner.

Run from the repo root:
    python3 tasks/rednote-trip-planner/dev/generate_data.py

Writes:
    environment/rednote                             (the CLI the agent uses; posts embedded)
    environment/app/travel_times.csv                (what the agent reads)
    environment/app/itinerary_schema.json           (what the agent reads)
    tests/ground_truth.json                         (what the verifier reads; hidden from the agent)
    dev/rendered_posts/n01.md ... n60.md            (readable copies of the posts, for review only)

Model
-----
Each PLACE has base facts (what its first post says) and a list of dated UPDATES (a later
comment, or a later post about the same place). The true facts used by the verifier are the
base facts with every update applied in date order, exactly as the task rule states: the
later-dated information is correct. Every update that matters for planning carries a `trap`
label so dev/analyze_traps.py can measure what happens when an agent misses it.

Post bodies state facts as of their posting date, so an older post about a place can disagree
with a newer one. Comment sections mix the dated updates with neutral chatter, in shuffled order.
"""
import base64
import copy
import csv
import json
import math
import random
import zlib
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
APP = TASK / "environment" / "app"
PREVIEW = TASK / "dev" / "rendered_posts"          # readable copies for reviewing the data
CLI_OUT = TASK / "environment" / "rednote"         # the CLI the agent uses (an HTTP client, no data)
API_DATA = TASK / "environment" / "api" / "data.json"   # served by the api container only
FULL_RATE = 0.30                                   # share of bookable slots that are already full
SEED = 329
LAST_COMMENT_DATE = "2026-11-28"

MON, TUE, WED, THU, FRI, SAT, SUN = range(7)
DAYNAME = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ALL = list(range(7))


def hours(*intervals, closed=(), days=None):
    open_days = [d for d in (days if days is not None else ALL) if d not in closed]
    return {str(d): ([list(iv) for iv in intervals] if d in open_days else []) for d in range(7)}


CLOSED = hours(days=[])

# The user's request, as stated in instruction.md. The verifier reads it from ground_truth.json.
REQUEST = dict(
    city="Chengdu",
    dates=["2026-12-06", "2026-12-07", "2026-12-08"],
    day_start="10:00", day_end="21:00",
    lunch_start=["11:00", "14:00"], dinner_start=["17:00", "20:00"], meal_min=60,
    min_attractions_per_day=2,
    must_visit=["p01", "p02"],      # Moonlight Panda Sanctuary, Old Lane Tea House
    budget=None,                    # filled in from BUDGET below
    slot_minutes=30,                # bookings (and so arrive times) are on the hour or half hour
    cancellation_fee=20,            # charged per cancelled booking; counts toward the budget
)
BUDGET = 480


def R(pid, name, xy, price, hrs, non_spicy_days, intro, **kw):
    return dict(pid=pid, name=name, city=kw.pop("city", "Chengdu"), category="restaurant", xy=xy,
                facts=dict(hours=hrs, price=price, non_spicy_days=non_spicy_days, closed_permanently=False),
                intro=intro, **kw)


def A(pid, name, xy, price, hrs, visit, intro, **kw):
    return dict(pid=pid, name=name, city=kw.pop("city", "Chengdu"), category="attraction", xy=xy,
                facts=dict(hours=hrs, price=price, visit_min=visit, closed_permanently=False),
                intro=intro, **kw)


def U(date, text, trap=None, **changes):
    """A dated comment that changes facts (changes may be empty for a purely informative comment)."""
    return dict(date=date, text=text, trap=trap, changes=changes)


def P(posted, author, title, extra="", trap=None, body=None, **changes):
    """A later post about the same place. Its body states the facts as of `posted`."""
    return dict(posted=posted, author=author, title=title, extra=extra, trap=trap, body=body, changes=changes)


PLACES = [
    # ------------------------------------------------------------------ attractions
    A("p01", "Moonlight Panda Sanctuary", (3.0, 15.0), 55, hours(("08:00", "18:00")), 150,
      "The pandas are most active in the morning, so go early if you can! The bamboo walkway is so pretty.",
      title="Moonlight Panda Sanctuary: go early to see them eat! 🐼", author="@pandalover", posted="2026-06-05",
      updates=[U("2026-10-25", "Note: they now close every Monday for maintenance, and the ticket went up to 75 CNY.",
                 trap="panda_monday_and_price", hours=hours(("08:00", "18:00"), closed=(MON,)), price=75)],
      later_posts=[P("2026-11-20", "@winterwanderer", "Panda Sanctuary in winter: shorter days, sleepier pandas ❄️🐼",
                     body="Heads up for anyone visiting this winter: from December 1 the sanctuary switches to winter hours. "
                          "It opens at 09:00 and closes at 16:30, and it's still closed on Mondays. Ticket is 75 CNY. "
                          "You need at least 2.5 hours to see everything.",
                     trap="panda_winter_hours", hours=hours(("09:00", "16:30"), closed=(MON,)))]),
    A("p02", "Old Lane Tea House", (-2.0, 3.0), 30, hours(("09:00", "21:00")), 60,
      "A century-old tea house in a quiet lane. Bamboo chairs, jasmine tea, and sometimes a storyteller.",
      title="Old Lane Tea House: bamboo chairs and jasmine tea 🍵", author="@slowtravel_amy", posted="2026-05-20",
      updates=[U("2026-11-03", "Since last week they've started closing on Tuesdays.",
                 trap="teahouse_tuesday", hours=hours(("09:00", "21:00"), closed=(TUE,)))],
      later_posts=[P("2026-08-01", "@tea_time_tina", "My favorite slow afternoon in Chengdu ☕️")]),
    A("p03", "Jade River Ancient Town", (-14.0, -9.0), 0, hours(("09:00", "20:00")), 120,
      "A bit far from downtown but so peaceful. Stone bridges and willow trees everywhere.",
      title="Jade River Ancient Town — stone bridges and willow trees 🌿", author="@slowtravel_amy", posted="2026-05-03",
      later_posts=[P("2026-09-14", "@photo_jun", "Jade River Ancient Town photo spots 📸")]),
    A("p04", "Wide Alley Lantern Street", (-3.0, 0.5), 0, hours(("10:00", "22:00")), 60,
      "Old courtyards turned into shops and tea stalls. The lanterns at dusk are magical.",
      title="Wide Alley Lantern Street at night is magical ✨", author="@citywalker", posted="2026-04-22",
      later_posts=[P("2026-10-03", "@yy_photo", "Wide Alley without the crowds? Here's how 🏮")]),
    A("p05", "People's Garden Teahouse Park", (-1.0, 0.8), 0, hours(("06:00", "22:00")), 60,
      "The most Chengdu thing you can do: tea, mahjong and ear cleaning in a park.",
      title="Ear cleaning and mahjong at People's Garden 🍵", author="@localvibes", posted="2026-03-15",
      later_posts=[P("2026-07-19", "@paul_t", "I tried ear cleaning in People's Garden 😅")]),
    A("p06", "East Gate Night Market", (2.0, 2.0), 0, hours(("17:00", "23:00")), 60,
      "Snacks, lights and street music. Go hungry!",
      title="East Gate Night Market: snacks, lights and street music 🌃", author="@nightowl", posted="2026-08-25",
      updates=[U("2026-11-15", "Since November the market only runs Thursday to Sunday.",
                 trap="night_market_days", hours=hours(("17:00", "23:00"), days=[THU, FRI, SAT, SUN]))],
      later_posts=[P("2026-10-01", "@dan_k", "East Gate Night Market snack ranking 🍢")]),
    A("p07", "Riverside Art Village", (12.0, -6.0), 0, hours(("10:00", "19:00")), 90,
      "A former factory turned into studios, cafés and murals.",
      title="Riverside Art Village: studios, cafés and murals 🎨", author="@artsy_jo", posted="2026-07-27"),
    A("p08", "Silk Brocade Museum", (4.0, 3.0), 0, hours(("09:00", "17:00"), closed=(MON,)), 90,
      "Watch artisans weave Shu brocade on giant wooden looms.",
      title="Shu brocade weaving at the Silk Brocade Museum 🧵", author="@textilenerd", posted="2026-04-10",
      updates=[U("2026-09-22", "They're now also closed on Tuesdays.", trap="silk_tuesday_closed",
                 hours=hours(("09:00", "17:00"), closed=(MON, TUE))),
               U("2026-11-12", "Good news, Tuesday opening is back as of this week! Only Mondays closed now.",
                 trap="silk_tuesday_reopened", hours=hours(("09:00", "17:00"), closed=(MON,)))],
      later_posts=[P("2026-10-05", "@art_wen", "Silk Brocade Museum is a hidden gem 🧶")]),
    A("p09", "Bamboo Shadow Temple", (2.0, -5.0), 20, hours(("08:30", "17:00")), 60,
      "Peaceful courtyards, incense and a vegetarian snack stall.",
      title="Quiet morning at Bamboo Shadow Temple 🎋", author="@zen_walker", posted="2026-05-09",
      updates=[U("2026-10-08", "They changed the hours: everyone now has to be out by 16:30.", trap="temple_closing",
                 hours=hours(("08:30", "16:30")))]),
    A("p10", "Sichuan Opera Mask Museum", (1.0, -2.5), 40, hours(("10:00", "17:30"), closed=(MON,)), 90,
      "Small museum but the face-changing mask collection is amazing.",
      title="Face-changing masks up close at the Sichuan Opera Mask Museum 🎭", author="@culture_kid", posted="2026-07-19"),
    A("p11", "Hibiscus Hill Lookout", (6.0, 8.0), 50, hours(("08:00", "18:00")), 120,
      "Cable car up, sweeping views on clear days.",
      title="Hibiscus Hill Lookout — best panorama of the city 🌄", author="@peakbagger", posted="2026-05-28",
      updates=[U("2026-11-02", "Heads up: the whole park is closed for renovation until March 2027.",
                 trap="lookout_renovation", hours=CLOSED)],
      later_posts=[P("2026-09-15", "@jiajia", "Sunset at Hibiscus Hill 🌇")]),
    A("p12", "Golden Sun Bird Ruins Museum", (-10.0, 5.0), 70, hours(("09:00", "18:00")), 120,
      "Bronze and gold artifacts from ancient Shu, 3,000 years old.",
      title="3,000-year-old gold masks at the Golden Sun Bird Ruins Museum ☀️", author="@historybuff", posted="2026-06-24",
      later_posts=[P("2026-10-11", "@museum_mia", "Don't skip the Golden Sun Bird museum! 🏺")]),
    A("p13", "Lotus Pond Monastery", (-1.0, 4.0), 0, hours(("08:00", "17:00")), 60,
      "A working monastery with a lotus pond and a lovely vegetarian canteen.",
      title="Lotus Pond Monastery: calm in the middle of the city 🪷", author="@zen_walker", posted="2026-06-02"),
    A("p14", "Tianfu Greenway Bike Loop", (8.0, 10.0), 30, hours(("08:00", "18:00")), 120,
      "Rent a bike and ride along the river and tea fields.",
      title="Cycling the Tianfu Greenway loop 🚲", author="@active_ally", posted="2026-08-08"),
    A("p15", "Museum of Tea Culture", (-5.0, 6.0), 15, hours(("10:00", "18:00"), closed=(MON,)), 60,
      "Learn how Sichuan teas are grown and brewed, with a tasting at the end.",
      title="Museum of Tea Culture — tasting included! 🍃", author="@cha_cha", posted="2026-07-06"),

    # ------------------------------------------------------------------ restaurants
    R("p16", "Lotus Leaf Dim Sum", (-1.5, 2.0), 90, hours(("11:00", "21:00")), ALL,
      "When you need a break from chili, come here. Har gow, char siu bao, rice rolls, all super fresh.",
      title="Cantonese dim sum in Chengdu?! Lotus Leaf is the real deal 🥟", author="@dumplingdiary", posted="2026-09-12",
      updates=[U("2026-10-09", "Went today and they're closed for renovation, no reopening date posted yet 😢",
                 trap="dimsum_renovation", hours=CLOSED)],
      later_posts=[P("2026-11-18", "@foodie_jay", "Lotus Leaf Dim Sum is BACK 🎉",
                     extra="They reopened last week after the renovation, same menu and same prices.",
                     trap="dimsum_reopened", hours=hours(("11:00", "21:00")))]),
    R("p17", "Grandma Chen's Home Kitchen", (-2.0, -2.0), 70, hours(("11:00", "14:00"), ("17:00", "21:00")), ALL,
      "Feels like eating at a friend's grandma's place. Home-style Sichuan dishes.",
      title="Grandma Chen's Home Kitchen: home-style Sichuan, and they'll make it plain 🏠", author="@homecooking", posted="2026-06-30",
      updates=[U("2026-10-12", "FYI they now close all day on Mondays.", trap="grandma_monday",
                 hours=hours(("11:00", "14:00"), ("17:00", "21:00"), closed=(MON,)))],
      later_posts=[P("2026-09-01", "@xiao_bai", "The most comforting tomato egg in Chengdu 🍅")]),
    R("p18", "Snow Mountain Yak Hotpot", (5.0, -6.5), 95, hours(("11:00", "22:00")), ALL,
      "Tibetan-style hotpot with yak meat. Not your usual Sichuan hotpot.",
      title="Tibetan yak hotpot with a clear bone broth 🐂", author="@highlandtaste", posted="2026-07-08",
      updates=[U("2026-11-08", "No more clear broth on weekends: on Saturdays and Sundays they only serve the spicy pot now.",
                 trap="yak_weekend_spicy", non_spicy_days=[MON, TUE, WED, THU, FRI])],
      later_posts=[P("2026-09-30", "@nana", "Yak butter tea + hotpot = perfect rainy day 🌧️")]),
    R("p19", "Bamboo Garden Vegetarian", (-3.5, 2.5), 80, hours(("11:00", "20:00"), closed=(TUE,)), ALL,
      "All vegetarian, temple-style food, gentle on the stomach.",
      title="Bamboo Garden Vegetarian — temple-style food 🌱", author="@greenplate", posted="2026-08-20",
      later_posts=[P("2026-10-17", "@lily_v", "The mock 'fish' at Bamboo Garden is unbelievable")]),
    R("p20", "Golden Duck Roast", (3.5, -1.5), 110, hours(("11:30", "14:00"), ("17:30", "21:00")), ALL,
      "Beijing-style roast duck with crispy skin.",
      title="Golden Duck Roast — crispy skin, zero chili 🦆", author="@dumplingdiary", posted="2026-10-03",
      later_posts=[P("2026-10-21", "@zoe_x", "Golden Duck Roast for a birthday dinner 🎂")]),
    R("p21", "Sunny Day Café", (-1.0, -1.5), 65, hours(("09:00", "18:00")), ALL,
      "Western brunch and sandwiches when you need a break.",
      title="Sunny Day Café — brunch when you need a break ☀️", author="@cafehopper", posted="2026-09-18",
      updates=[U("2026-11-22", "From December 1 they switch to winter hours and close at 15:00.", trap="cafe_winter_hours",
                 hours=hours(("09:00", "15:00")))]),
    R("p22", "Harbor Congee House", (1.0, 0.5), 55, hours(("07:00", "15:00")), ALL,
      "Silky Cantonese congee, the comfiest breakfast and lunch.",
      title="Harbor Congee House — the comfiest breakfast & lunch 🥣", author="@morningperson", posted="2026-07-02",
      updates=[U("2026-11-05", "Good news: since November they're open 07:00–21:00, so you can go for dinner too!",
                 trap="congee_dinner", hours=hours(("07:00", "21:00")))],
      later_posts=[P("2026-08-20", "@nightowl", "Wish Harbor Congee did dinner… 🥲")]),
    R("p23", "Pearl Garden Hunan Kitchen", (-4.0, -3.0), 85, hours(("11:00", "21:30")), [],
      "Hunan food is all about fresh chilies. The smoked pork is incredible.",
      title="Pearl Garden Hunan Kitchen — even spicier than Sichuan food? 🌶️", author="@spicequeen", posted="2026-06-16",
      updates=[U("2026-10-22", "Update: they added a no-chili menu this fall, and they can make any dish fully non-spicy now.",
                 trap="hunan_no_chili", non_spicy_days=ALL)],
      later_posts=[P("2026-07-10", "@ruby_h", "Pearl Garden made me cry (in a good way) 🔥")]),
    R("p24", "Ma's Noodle House", (-0.5, 1.5), 45, hours(("10:30", "20:30"), closed=(WED,)), ALL,
      "Tiny shop with a huge menu. Best dan dan noodles I've ever had.",
      title="Best dan dan noodles I've ever had — Ma's Noodle House 🍜", author="@noodlehunter", posted="2026-07-21",
      updates=[U("2026-10-18", "Heads up, they changed the recipe this autumn. Every sauce now has chili oil mixed in "
                               "and they can't make it plain anymore.", trap="noodles_now_spicy", non_spicy_days=[])],
      later_posts=[P("2026-09-05", "@ann_eats", "Ma's Noodle House beef noodles 😋")]),
    R("p25", "Copper Pot Hotpot", (0.5, -0.5), 60, hours(("11:00", "22:00")), ALL,
      "Rich, numbing broth, plus a clear mushroom broth for people who don't eat spicy.",
      title="Hidden gem: Copper Pot Hotpot near Chunxi Road 🍲", author="@spicyfoodie", posted="2026-08-14",
      updates=[U("2026-11-10", "Went last week. The shop has closed for good, the space is empty now 😢",
                 trap="hotpot_closed", closed_permanently=True, hours=CLOSED)],
      later_posts=[P("2026-11-01", "@chengdu_li", "Copper Pot's mushroom broth is perfect for kids 👶")]),
    R("p26", "Little Wonton Shop", (0.5, 1.0), 35, hours(("10:00", "20:00")), ALL,
      "Clear-broth wontons, a tiny shop run by an old couple.",
      title="Little Wonton Shop: the cheapest good meal in town 🥟", author="@budget_bo", posted="2026-07-15",
      updates=[U("2026-11-09", "They renovated and raised prices, it's about 70 per person now.", trap="wonton_price", price=70)],
      later_posts=[P("2026-08-15", "@student_sam", "35 CNY dinner that keeps me alive 😂")]),
    R("p27", "Jade Garden Kitchen", (-2.0, 4.0), 75, hours(("11:00", "20:30"), closed=(SUN,)), ALL,
      "Light Huaiyang-style dishes, nothing heavy.",
      title="Jade Garden Kitchen — light, elegant dishes 🍃", author="@greenplate", posted="2026-09-02"),
    R("p28", "Bao Bao Bun Bar", (2.0, -1.0), 40, hours(("07:00", "13:30")), ALL,
      "Steamed buns, soy milk and noodles. Locals queue every morning.",
      title="Bao Bao Bun Bar — breakfast like a local 🥯", author="@morningperson", posted="2026-08-11",
      later_posts=[P("2026-10-20", "@lulu", "Bao Bao's pork buns are elite")]),
    R("p29", "Red Lantern Skewers", (-0.5, -1.0), 60, hours(("17:00", "23:59")), [],
      "Late-night chuanchuan in a bubbling red oil pot.",
      title="Late-night chuanchuan at Red Lantern 🔥🔥🔥", author="@spicequeen", posted="2026-08-02"),
    R("p30", "Fire Dragon Fish", (2.5, 1.0), 120, hours(("11:00", "22:00")), [],
      "A whole fish drowning in dried chilies and peppercorns.",
      title="Fire Dragon Fish: a whole fish drowning in chili 🐟🌶️", author="@spicequeen", posted="2026-09-01"),
    R("p31", "Old Chengdu Rabbit Head", (1.5, 2.5), 50, hours(("11:00", "22:00")), [],
      "Classic Chengdu snack, braised in a fiery marinade.",
      title="Dare to try rabbit head? 🐰🌶️", author="@bravefoodie", posted="2026-08-11"),
    R("p32", "Willow Bridge Kitchen", (-2.5, -0.5), 75, hours(("11:00", "21:00")), [],
      "They market themselves as 'mild Sichuan for beginners'.",
      title="Willow Bridge Kitchen — 'mild' Sichuan for beginners? 🤔", author="@honestreviews", posted="2026-10-14"),
    R("p33", "Sky Noodle Bar", (0.0, -2.0), 30, hours(("08:00", "20:00")), [],
      "Cheap and fast Chongqing-style noodles.",
      title="Sky Noodle Bar: 30 CNY and you're full 🍜", author="@student_sam", posted="2026-09-09"),
    R("p34", "Mala Pot Corner", (3.0, 0.0), 55, hours(("11:00", "22:00")), [],
      "Pick your ingredients and they stir-fry them in a mala sauce.",
      title="Mala Pot Corner — build your own dry pot 🥘", author="@bravefoodie", posted="2026-10-02"),

    # ------------------------------------------------------------------ other cities
    R("p35", "Riverbend Night Hotpot", (-260.0, -150.0), 110, hours(("11:00", "23:00")), ALL,
      "Riverside tables, half-and-half pot with a clear broth side.", city="Chongqing",
      title="Chongqing trip day 2: Riverbend Night Hotpot with a river view 🌉", author="@roadtrip_rui", posted="2026-10-05",
      where="in Chongqing"),
    A("p36", "Lantern Cliff", (-265.0, -145.0), 0, hours(("09:00", "23:00")), 90,
      "Stilted buildings on a cliff, glowing at night.", city="Chongqing",
      title="Chongqing must-see: Lantern Cliff lit up at night 🏮", author="@roadtrip_rui", posted="2026-10-06",
      where="in Chongqing"),
    A("p37", "Leshan Stone Buddha", (40.0, -110.0), 80, hours(("07:30", "18:00")), 240,
      "Take the boat for the full view.", city="Leshan",
      title="Day trip idea: the giant stone Buddha in Leshan 🙏", author="@weekendaway", posted="2026-06-12",
      where="in Leshan, about 2 hours from Chengdu by train"),
    R("p38", "Old Wall Biangbiang Noodles", (400.0, 520.0), 35, hours(("10:00", "21:00")), ALL,
      "Hand-pulled noodles as wide as a belt.", city="Xi'an",
      title="Saving for my Xi'an trip: hand-pulled biangbiang noodles 🍜", author="@roadtrip_rui", posted="2026-09-25",
      where="next to the old city wall in Xi'an"),
    A("p39", "West Lake Tea Terrace", (1200.0, 300.0), 25, hours(("08:00", "18:00")), 90,
      "Longjing tea with a view of the lake.", city="Hangzhou",
      title="Someday: tea on the West Lake terraces 🫖", author="@weekendaway", posted="2026-07-30",
      where="by West Lake in Hangzhou"),
    A("p40", "Golden Summit of Mount Emei", (-30.0, -130.0), 160, hours(("06:00", "18:00")), 300,
      "Sunrise above a sea of clouds.", city="Emeishan",
      title="Mount Emei sunrise bucket list ☁️", author="@peakbagger", posted="2026-08-30",
      where="on Mount Emei, about 2.5 hours from Chengdu"),
]

# ---------------------------------------------------------------------------- chatter
# NEUTRAL chatter never implies a recent visit, so it can appear after a place changed or closed.
CHATTER_NEUTRAL = [
    "Saving this!! 😍", "Adding to my list for next month.", "Is it worth going if it rains?",
    "Thanks for sharing, super helpful 🙏", "Is it easy to get there by metro?", "Bookmarked for my trip with my sister.",
    "Love your posts!", "So jealous, I'm still in Shanghai 😭", "Do they accept foreign cards?", "Is it kid-friendly?",
    "Did you need to book in advance?", "My friend recommended this too.", "Going to Chengdu in spring, noted!",
    "Which metro station is closest?", "Following for more Chengdu tips 👀",
]
# VISIT chatter describes a visit, so it only appears before the place's first fact-changing update.
CHATTER_VISIT = [
    "Went with my mom, she loved it.", "The photos don't do it justice.", "We went as a group of six, no problem.",
    "Came here on my birthday 🎂", "First time in Chengdu and this was a highlight.", "Can confirm, the vibe is great.",
    "Took the didi from Chunxi Road, pretty quick.", "Hmm, I thought it was just okay.", "Lots of tourists but still worth it.",
    "Wore the wrong shoes, lesson learned 😂", "10/10 would go again", "Totally agree with this post!",
]
CHATTER_RESTAURANT = [
    "The portions are big, share if you can.", "Service was a bit slow but friendly.", "The tea they serve is free 🫖",
    "I ordered too much and regret nothing.", "Went twice in one week 😅", "The dessert is underrated.",
    "Not much seating, we waited 20 min.", "Their pickles are so good.",
]
CHATTER_ATTRACTION = [
    "Golden hour photos here are 💯", "Got lost twice lol", "The gift shop is cute.", "Audio guide was worth it.",
    "So many cats around 🐈", "Perfect for a slow day.", "The view from the top is amazing.",
]
USERS = ["@lin_w", "@foodie_jay", "@k_zhang", "@xiaoyu", "@mo_mo", "@hannah_z", "@jiajia", "@paul_t", "@lily_v",
         "@art_wen", "@hot_hot", "@kevin_t", "@zoe_x", "@sam_li", "@lulu", "@yy_photo", "@dan_k", "@mia_c",
         "@tianyi", "@ruby_h", "@nana", "@ming_eats", "@cha_cha", "@river_k", "@cq_local", "@zhou_c", "@ann_eats",
         "@sue_travel", "@trip_notes", "@local_sun", "@pearl_fan", "@congee_fan", "@budget_bo", "@leo_g", "@ivy_w"]


# ---------------------------------------------------------------------------- fact text
def describe_hours(h):
    open_days = [d for d in range(7) if h[str(d)]]
    if not open_days:
        return "Closed at the moment."
    patterns = {tuple(tuple(iv) for iv in h[str(d)]) for d in open_days}
    assert len(patterns) == 1, "every open day must share one pattern"
    pat = next(iter(patterns))
    times = f"lunch {pat[0][0]}–{pat[0][1]}, dinner {pat[1][0]}–{pat[1][1]}" if len(pat) == 2 \
        else f"{pat[0][0]}–{pat[0][1]}"
    closed = [d for d in range(7) if d not in open_days]
    if not closed:
        return f"Open every day, {times}."
    if len(open_days) <= 4 and open_days == list(range(open_days[0], open_days[-1] + 1)):
        return f"Open {DAYNAME[open_days[0]]} to {DAYNAME[open_days[-1]]}, {times}."
    return f"Open {times}, closed on {' and '.join(DAYNAME[d] + 's' for d in closed)}."


def describe_spice(days):
    if days == ALL:
        return "Nothing has to be spicy: they can make every dish with no chili at all."
    if not days:
        return "Every dish here comes with chili, there's no plain option."
    return "They have a non-spicy option on some days."


def describe_facts(place, facts):
    parts = [describe_hours(facts["hours"])]
    if place["category"] == "restaurant":
        parts.insert(0, f"About {facts['price']} CNY per person.")
        parts.append(describe_spice(facts["non_spicy_days"]))
    else:
        parts.insert(0, "Free entry." if facts["price"] == 0 else f"Ticket {facts['price']} CNY.")
        h, m = divmod(facts["visit_min"], 60)
        dur = f"{h} hours" if m == 0 else f"{h + m / 60:g} hours"
        parts.append(f"Plan at least {dur if facts['visit_min'] != 60 else 'an hour'} here.")
    return " ".join(parts)


def apply(facts, changes):
    f = copy.deepcopy(facts)
    f.update(copy.deepcopy(changes))
    return f


def events(place):
    """All dated fact-changing events: comments and later posts."""
    ev = [dict(date=u["date"], trap=u["trap"], changes=u["changes"]) for u in place.get("updates", [])]
    ev += [dict(date=p["posted"], trap=p["trap"], changes=p["changes"]) for p in place.get("later_posts", []) if p["changes"]]
    return sorted(ev, key=lambda e: e["date"])


def facts_at(place, date, skip_trap=None):
    f = copy.deepcopy(place["facts"])
    for e in events(place):
        if e["date"] <= date and e["trap"] != skip_trap:
            f = apply(f, e["changes"])
    return f


def true_facts(place, skip_trap=None):
    return facts_at(place, "9999-12-31", skip_trap)


def travel_min(a, b):
    return int(round(6 + 3.0 * math.dist(a, b)))


# ---------------------------------------------------------------------------- build
def build_posts(rng):
    posts = []  # (pid, title, author, posted, body, comments)
    for pl in PLACES:
        where = pl.get("where", "in Chengdu")
        body = f"{pl['intro']} It's {where}. {describe_facts(pl, facts_at(pl, pl['posted']))}"
        posts.append(dict(pid=pl["pid"], title=pl["title"], author=pl["author"], posted=pl["posted"], body=body,
                          updates=pl.get("updates", [])))
        for lp in pl.get("later_posts", []):
            b = lp["body"] or (f"{lp['extra']} " if lp["extra"] else "") + f"{pl['name']} {where}. " + \
                describe_facts(pl, facts_at(pl, lp["posted"]))
            posts.append(dict(pid=pl["pid"], title=lp["title"], author=lp["author"], posted=lp["posted"], body=b,
                              updates=[]))
    assert len(posts) == 60, len(posts)
    rng.shuffle(posts)
    return posts


def random_date(rng, start, end="2026-11-28"):
    import datetime as dt
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    return (a + dt.timedelta(days=rng.randint(0, max(0, (b - a).days)))).isoformat()


def make_comments(post, cat, first_change, rng):
    """Comments = the post's dated updates + chatter. Chatter dated on or after the place's first
    fact-changing update is always neutral, so no comment contradicts the latest facts.
    Likes mimic a real app: older chatter has gathered likes, fresh update comments have few, so the
    default "hot" ordering pushes the updates down past the first page."""
    n_chat = rng.randint(8, 13) - len(post["updates"])
    visit_pool = CHATTER_VISIT + (CHATTER_RESTAURANT if cat == "restaurant" else CHATTER_ATTRACTION)
    neutral, visit = rng.sample(CHATTER_NEUTRAL, len(CHATTER_NEUTRAL)), rng.sample(visit_pool, len(visit_pool))
    comments = []
    for _ in range(n_chat):
        d = random_date(rng, post["posted"])
        use_neutral = (first_change and d >= first_change) or not visit
        text = (neutral if use_neutral else visit).pop()
        likes = rng.randint(1, 40) if use_neutral else rng.randint(12, 180)
        comments.append(dict(user=rng.choice(USERS), date=d, likes=likes, text=text))
    comments += [dict(user=rng.choice(USERS), date=u["date"], likes=rng.randint(0, 6), text=u["text"])
                 for u in post["updates"]]
    rng.shuffle(comments)
    return comments


def render_md(nid, post, cat, comments):
    """Human-readable copy of a post for reviewing the data (not given to the agent)."""
    lines = [f"# {nid}: {post['title']}", f"#{cat}", f"Posted by {post['author']} · {post['posted']}", "",
             post["body"], "", f"--- Comments ({len(comments)}, newest first)"]
    lines += [f"{c['user']} · {c['date']} · ♥{c['likes']}: {c['text']}"
              for c in sorted(comments, key=lambda c: c["date"], reverse=True)]
    return "\n".join(lines) + "\n"


def slot_times():
    return [f"{h:02d}:{m:02d}" for h in range(6, 24) for m in (0, 30)]


def full_slots():
    """Already-full booking slots, per 'place|date'. Uses its own RNG so posts stay unchanged."""
    rng = random.Random(SEED + 1)
    out = {}
    for pl in PLACES:
        if pl["city"] != "Chengdu":
            continue
        for date in REQUEST["dates"]:
            full = [t for t in slot_times() if rng.random() < FULL_RATE]
            if full:
                out[f"{pl['pid']}|{date}"] = full
    return out


def build_truth(note_to_place, skip_trap=None, budget=None):
    """Ground truth with every update applied, or (for analysis) with one labelled update ignored."""
    truth = {"request": dict(REQUEST, budget=budget or BUDGET), "notes": note_to_place, "places": {},
             "travel_min": {}, "full_slots": full_slots(),
             "traps": sorted({e["trap"] for p in PLACES for e in events(p) if e["trap"]})}
    for pl in PLACES:
        f = true_facts(pl, skip_trap)
        truth["places"][pl["pid"]] = dict(name=pl["name"], city=pl["city"], category=pl["category"], **f)
    pxy = {"hotel": (0.0, 0.0), **{p["pid"]: p["xy"] for p in PLACES}}
    for a in pxy:
        truth["travel_min"][a] = {b: travel_min(pxy[a], pxy[b]) for b in pxy}
    return truth


def main():
    assert len({p["pid"] for p in PLACES}) == len(PLACES)
    for pl in PLACES:
        for u in pl.get("updates", []):
            assert u["date"] >= pl["posted"]
    rng = random.Random(SEED)
    posts = build_posts(rng)
    by_pid = {p["pid"]: p for p in PLACES}

    PREVIEW.mkdir(parents=True, exist_ok=True)
    for f in PREVIEW.glob("*.md"):
        f.unlink()
    note_to_place, cli_posts = {}, []
    for i, post in enumerate(posts, 1):
        nid = f"n{i:02d}"
        note_to_place[nid] = post["pid"]
        pl = by_pid[post["pid"]]
        first_change = min((e["date"] for e in events(pl)), default=None)
        comments = make_comments(post, pl["category"], first_change, rng)
        cli_posts.append(dict(id=nid, title=post["title"], tag=pl["category"], author=post["author"],
                              posted=post["posted"], body=post["body"], comments=comments))
        (PREVIEW / f"{nid}.md").write_text(render_md(nid, post, pl["category"], comments), encoding="utf-8")

    # The posts and the booking system live in the api container (environment/api/data.json);
    # the agent's container only gets the HTTP client.
    import datetime as dt
    true = {pl["pid"]: true_facts(pl) for pl in PLACES}
    booking_hours = {pid: {d: ([] if f["closed_permanently"] else f["hours"][str(dt.date.fromisoformat(d).weekday())])
                           for d in REQUEST["dates"]} for pid, f in true.items()}
    API_DATA.parent.mkdir(parents=True, exist_ok=True)
    API_DATA.write_text(json.dumps(dict(posts=cli_posts, place_of_post=note_to_place, full_slots=full_slots(),
                                        bookable_dates=REQUEST["dates"], booking_hours=booking_hours,
                                        cancellation_fee=REQUEST["cancellation_fee"]),
                                   ensure_ascii=False) + "\n", encoding="utf-8")
    CLI_OUT.write_text((TASK / "dev" / "rednote_cli.py").read_text())
    CLI_OUT.chmod(0o755)

    # travel times, by post ID (posts about the same place share a location)
    xy = {"hotel": (0.0, 0.0), **{n: by_pid[p]["xy"] for n, p in note_to_place.items()}}
    ids = ["hotel"] + list(note_to_place)
    with open(APP / "travel_times.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["from"] + ids)
        for a in ids:
            w.writerow([a] + [travel_min(xy[a], xy[b]) for b in ids])

    schema = {
        "description": "Write /app/itinerary.json in this format. Times are 24-hour HH:MM. "
                       "List each day's stops in time order. 'type' is 'restaurant' or 'attraction'.",
        "example": {"days": [{"date": "2026-12-06", "stops": [
            {"note_id": "n98", "type": "attraction", "arrive": "10:30", "leave": "12:00"},
            {"note_id": "n99", "type": "restaurant", "arrive": "12:20", "leave": "13:30"}]}]},
    }
    (APP / "itinerary_schema.json").write_text(json.dumps(schema, indent=2) + "\n")

    truth = build_truth(note_to_place)
    (TASK / "tests" / "ground_truth.json").write_text(json.dumps(truth, indent=1) + "\n")
    print(f"wrote {len(posts)} posts about {len(PLACES)} places, travel_times.csv, ground_truth.json "
          f"({len(truth['traps'])} labelled updates)")


if __name__ == "__main__":
    main()
