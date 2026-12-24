"""Deterministic generator for expanded sample travel datasets (16 Indian cities)."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

CITIES = [
    "Delhi", "Mumbai", "Hyderabad", "Bengaluru", "Chennai",
    "Goa", "Jaipur", "Kochi", "Kolkata", "Pune",
    "Ahmedabad", "Lucknow", "Indore", "Varanasi", "Udaipur", "Thiruvananthapuram",
]

COORDS = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Hyderabad": (17.3850, 78.4867),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Goa": (15.2993, 74.1240),
    "Jaipur": (26.9124, 75.7873),
    "Kochi": (9.9312, 76.2673),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
    "Lucknow": (26.8467, 80.9462),
    "Indore": (22.7196, 75.8577),
    "Varanasi": (25.3176, 82.9739),
    "Udaipur": (24.5854, 73.7125),
    "Thiruvananthapuram": (8.5241, 76.9366),
}

POPULAR_ROUTES = {
    ("Delhi", "Mumbai"), ("Mumbai", "Delhi"),
    ("Delhi", "Bengaluru"), ("Bengaluru", "Delhi"),
    ("Delhi", "Goa"), ("Goa", "Delhi"),
    ("Mumbai", "Goa"), ("Goa", "Mumbai"),
    ("Hyderabad", "Bengaluru"), ("Bengaluru", "Hyderabad"),
    ("Chennai", "Bengaluru"), ("Bengaluru", "Chennai"),
    ("Delhi", "Jaipur"), ("Jaipur", "Delhi"),
    ("Mumbai", "Pune"), ("Pune", "Mumbai"),
    ("Kolkata", "Delhi"), ("Delhi", "Kolkata"),
    ("Delhi", "Varanasi"), ("Varanasi", "Delhi"),
    ("Mumbai", "Udaipur"), ("Udaipur", "Mumbai"),
    ("Ahmedabad", "Kochi"), ("Kochi", "Ahmedabad"),
}

AIRLINES = [
    ("IndiGo", "6E", 4.2),
    ("Air India", "AI", 4.4),
    ("Akasa Air", "QP", 4.1),
    ("SpiceJet", "SG", 3.9),
    ("Air India Express", "IX", 4.0),
]


def _haversine_km(c1: str, c2: str) -> float:
    lat1, lon1 = map(math.radians, COORDS[c1])
    lat2, lon2 = map(math.radians, COORDS[c2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def _format_time(minutes: int) -> str:
    return f"{(minutes // 60) % 24:02d}:{minutes % 60:02d}"


def generate_flights(rng: random.Random) -> list[dict]:
    flights = []
    idx = 1
    for src in CITIES:
        for dst in CITIES:
            if src == dst:
                continue
            dist_km = _haversine_km(src, dst)
            nonstop_hours = max(0.9, round(0.45 + dist_km / 760.0, 2))
            base_price = int(2000 + dist_km * 3.1)
            n_flights = 3 if (src, dst) in POPULAR_ROUTES else 2

            # Option 1: Fastest (non-stop, prime-time)
            # Option 2: Cheapest (1-stop or early/late, lower fare)
            # Option 3 (when popular): Best Value (non-stop, mid-day, balanced fare)
            dep_slots = [
                rng.choice([420, 480, 540, 600, 1020, 1080]),  # morning/evening
                rng.choice([330, 360, 780, 840]),              # early/afternoon
                rng.choice([660, 720, 900, 960]),              # midday
            ]
            chosen_airlines = rng.sample(AIRLINES, n_flights)

            for i in range(n_flights):
                airline, prefix, base_rating = chosen_airlines[i]
                dep_min = dep_slots[i]
                if i == 1 and dist_km > 450:
                    stops = 1
                    dur_h = round(nonstop_hours + rng.uniform(1.5, 2.4), 2)
                    price = int(base_price * rng.uniform(0.78, 0.88))
                    baggage = rng.choice(["7 kg cabin only", "15 kg check-in"])
                    rating = round(max(3.8, base_rating - 0.1), 1)
                elif i == 0:
                    stops = 0
                    dur_h = nonstop_hours
                    price = int(base_price * rng.uniform(1.05, 1.22))
                    baggage = rng.choice(["15 kg check-in", "20 kg check-in", "25 kg check-in"])
                    rating = round(min(4.7, base_rating + 0.2), 1)
                else:
                    stops = 0
                    dur_h = round(nonstop_hours + 0.08, 2)
                    price = int(base_price * rng.uniform(0.92, 1.02))
                    baggage = rng.choice(["15 kg check-in", "20 kg check-in"])
                    rating = round(min(4.7, base_rating + 0.1), 1)

                # Realistic price ending (00, 50, 99)
                price = (price // 100) * 100 + rng.choice([0, 50, 99])
                price = max(2199, min(price, 10999))

                arr_min = dep_min + int(round(dur_h * 60))
                if arr_min >= 1435:
                    dep_min = 600 + i * 90
                    arr_min = dep_min + int(round(dur_h * 60))

                fnum = f"{prefix}-{rng.randint(100, 999) if prefix in ('AI', 'IX') else rng.randint(1000, 8999)}"
                flights.append({
                    "id": f"FL{idx:03d}",
                    "airline": airline,
                    "flight_number": fnum,
                    "source": src,
                    "destination": dst,
                    "departure_time": _format_time(dep_min),
                    "arrival_time": _format_time(arr_min),
                    "duration_hours": dur_h,
                    "price_inr": price,
                    "stops": stops,
                    "baggage": baggage,
                    "rating": rating,
                })
                idx += 1
    return flights


CITY_AREAS = {
    "Delhi": ["Connaught Place", "Paharganj", "Aerocity", "Karol Bagh", "Hauz Khas"],
    "Mumbai": ["Colaba", "Marine Drive", "Bandra West", "Andheri East", "Juhu"],
    "Hyderabad": ["Banjara Hills", "Hitech City", "Secunderabad", "Jubilee Hills", "Old City"],
    "Bengaluru": ["MG Road", "Indiranagar", "Koramangala", "Whitefield", "Jayanagar"],
    "Chennai": ["Mylapore", "T Nagar", "Adyar", "Guindy", "Egmore"],
    "Goa": ["Baga", "Candolim", "Anjuna", "Palolem", "Panjim"],
    "Jaipur": ["Bani Park", "C-Scheme", "Malviya Nagar", "MI Road", "Amer Road"],
    "Kochi": ["Fort Kochi", "Ernakulam", "Marine Drive", "Edappally", "Vypeen"],
    "Kolkata": ["Park Street", "Esplanade", "Salt Lake", "Ballygunge", "New Town"],
    "Pune": ["Koregaon Park", "Deccan Gymkhana", "Viman Nagar", "Shivajinagar", "Baner"],
    "Ahmedabad": ["Navrangpura", "SG Highway", "Satellite", "Ashram Road", "Prahlad Nagar"],
    "Lucknow": ["Hazratganj", "Gomti Nagar", "Alambagh", "Aminabad", "Indira Nagar"],
    "Indore": ["Vijay Nagar", "Palasia", "MG Road", "Rau", "Bhawarkuan"],
    "Varanasi": ["Dashashwamedh", "Assi Ghat", "Cantonment", "Godowlia", "Lanka"],
    "Udaipur": ["Lake Pichola", "Fateh Sagar", "Hiran Magri", "Bapu Bazar", "Old City"],
    "Thiruvananthapuram": ["Kovalam", "MG Road", "Kazhakkoottam", "Vazhuthacaud", "Pattom"],
}


def generate_hotels(rng: random.Random) -> list[dict]:
    hotels = []
    idx = 1
    tiers = [
        # 3 budget (<= 2500)
        ("Backpacker Hostel", 1150, 3.8, 2, ["Wi-Fi", "AC", "Locker"], "Dorm Bed"),
        ("City Budget Inn", 1750, 4.0, 2, ["Wi-Fi", "AC", "Parking"], "Standard Room"),
        ("Traveller Guest House", 2250, 4.1, 3, ["Wi-Fi", "AC", "Breakfast"], "Standard Room"),
        # 4 mid-range (2600 - 5500)
        ("Comfort Residency", 2950, 4.2, 3, ["Wi-Fi", "Breakfast", "Parking"], "Deluxe Room"),
        ("Urban Boutique Stay", 3650, 4.4, 4, ["Wi-Fi", "Breakfast", "Gym"], "Deluxe Room"),
        ("Central Park Hotel", 4350, 4.5, 4, ["Wi-Fi", "Pool", "Breakfast", "Gym"], "Executive Room"),
        ("Heritage Courtyard", 5100, 4.6, 4, ["Wi-Fi", "Pool", "Restaurant", "Breakfast"], "Premium Room"),
        # 2 premium (>= 5600)
        ("Grand Horizon Suites", 6900, 4.7, 5, ["Wi-Fi", "Pool", "Spa", "Restaurant", "Gym"], "Suite"),
        ("Royal Crest Palace", 9800, 4.9, 5, ["Wi-Fi", "Pool", "Spa", "Restaurant", "Room Service", "Airport Shuttle"], "Luxury Suite"),
    ]
    for city in CITIES:
        areas = CITY_AREAS[city]
        for t_idx, (suffix, base_p, rating, stars, amenities, rtype) in enumerate(tiers):
            area = areas[t_idx % len(areas)]
            price = base_p + rng.randint(-150, 200)
            price = max(900, (price // 50) * 50)
            if city in ("Goa", "Kochi", "Udaipur") and t_idx >= 7:
                rtype = "Villa" if t_idx == 8 else "Cottage"
            name = f"{area} {suffix}"
            hotels.append({
                "id": f"HT{idx:03d}",
                "name": name,
                "city": city,
                "area": area,
                "price_per_night_inr": price,
                "rating": rating,
                "stars": stars,
                "amenities": amenities,
                "distance_from_center_km": round(rng.uniform(0.4, 9.5), 1),
                "room_type": rtype,
            })
            idx += 1
    return hotels


PLACES_BY_CITY = {
    "Delhi": [
        ("Red Fort", "Heritage", 4.6, 50, 2.5, "Morning", "17th-century Mughal fortress and UNESCO World Heritage monument."),
        ("Qutub Minar", "Heritage", 4.7, 40, 2.0, "Morning", "73-metre brick minaret surrounded by ancient Indo-Islamic ruins."),
        ("Humayun's Tomb", "Heritage", 4.7, 40, 2.0, "Afternoon", "Mughal garden tomb that inspired the Taj Mahal's architecture."),
        ("India Gate", "Heritage", 4.6, 0, 1.5, "Evening", "Iconic war memorial arch and lively evening promenade."),
        ("Lotus Temple", "Religious", 4.6, 0, 1.5, "Afternoon", "Flower-shaped Bahai House of Worship known for quiet reflection."),
        ("Akshardham Temple", "Religious", 4.8, 0, 3.0, "Evening", "Grand sandstone temple complex with cultural exhibitions."),
        ("Jama Masjid", "Religious", 4.6, 0, 1.5, "Morning", "One of India's largest mosques overlooking Old Delhi."),
        ("National Museum", "Museum", 4.4, 20, 2.5, "Afternoon", "Extensive collection of Indian archaeology, art, and manuscripts."),
        ("National Gandhi Museum", "Museum", 4.5, 0, 1.5, "Afternoon", "Museum dedicated to Mahatma Gandhi's life and philosophy."),
        ("Chandni Chowk Food Walk", "Food", 4.7, 0, 2.5, "Evening", "Historic Old Delhi lanes famous for parathas, chaat, and jalebis."),
        ("Connaught Place Cafes", "Food", 4.4, 0, 2.0, "Evening", "Georgian-style colonnades packed with iconic restaurants and bakeries."),
        ("Dilli Haat", "Shopping", 4.5, 30, 2.0, "Evening", "Open-air craft bazaar showcasing handicrafts and regional cuisines."),
        ("Sarojini Nagar Market", "Shopping", 4.3, 0, 2.5, "Afternoon", "Bustling street market popular for budget fashion and accessories."),
        ("Lodhi Garden", "Nature", 4.7, 0, 1.5, "Morning", "Lush 90-acre heritage park dotted with 15th-century tombs."),
        ("Sanjay Van", "Nature", 4.4, 0, 2.0, "Morning", "Sprawling urban forest trail ideal for birdwatching and walks."),
    ],
    "Mumbai": [
        ("Gateway of India", "Heritage", 4.6, 0, 1.5, "Morning", "Iconic waterfront arch monument overlooking the Arabian Sea."),
        ("Elephanta Caves", "Heritage", 4.5, 40, 3.5, "Morning", "Ancient rock-cut cave temples reached by ferry from Gateway."),
        ("Chhatrapati Shivaji Terminus", "Heritage", 4.7, 0, 1.0, "Afternoon", "UNESCO-listed Victorian Gothic railway station."),
        ("Marine Drive", "Beach", 4.7, 0, 2.0, "Evening", "Scenic 3-km crescent promenade along the coast at sunset."),
        ("Juhu Beach", "Beach", 4.3, 0, 2.0, "Evening", "Lively urban beach famous for sunset views and pav bhaji."),
        ("Aksa Beach", "Beach", 4.2, 0, 2.0, "Evening", "Quiet sandy stretch on Malad's coast away from city crowds."),
        ("CSMVS Museum", "Museum", 4.6, 150, 2.5, "Afternoon", "Premier art and history museum in an Indo-Saracenic building."),
        ("Dr. Bhau Daji Lad Museum", "Museum", 4.5, 20, 1.5, "Afternoon", "Mumbai's oldest museum showcasing city heritage and crafts."),
        ("Siddhivinayak Temple", "Religious", 4.8, 0, 1.5, "Morning", "Revered Lord Ganesha temple in Prabhadevi."),
        ("Haji Ali Dargah", "Religious", 4.6, 0, 1.5, "Evening", "15th-century mosque set on an islet linked by a causeway."),
        ("Colaba Causeway", "Shopping", 4.3, 0, 2.0, "Evening", "Lively street market for fashion, antiques, and cafes."),
        ("Crawford Market", "Shopping", 4.2, 0, 1.5, "Morning", "Historic colonial market hall for spices, fruits, and dry goods."),
        ("Mohammed Ali Road", "Food", 4.5, 0, 2.0, "Evening", "Famous street food hub for kebabs, biryanis, and malpua."),
        ("Bandra Cafe Trail", "Food", 4.5, 0, 2.0, "Evening", "Trendy neighbourhood walk of artisanal bakeries and Irani cafes."),
        ("Sanjay Gandhi National Park", "Nature", 4.5, 85, 3.0, "Morning", "Forested national park with Kanheri Caves and cycling trails."),
    ],
    "Goa": [
        ("Baga Beach", "Beach", 4.5, 0, 2.5, "Evening", "Popular North Goa beach known for water sports and shacks."),
        ("Calangute Beach", "Beach", 4.4, 0, 2.0, "Evening", "Expansive golden beach with lively seaside cafes."),
        ("Palolem Beach", "Beach", 4.8, 0, 3.0, "Evening", "Crescent-shaped South Goa bay framed by palm trees."),
        ("Anjuna Beach", "Beach", 4.5, 0, 2.0, "Evening", "Rocky cove famous for sunset views and bohemian vibe."),
        ("Basilica of Bom Jesus", "Heritage", 4.7, 0, 1.5, "Morning", "UNESCO World Heritage church housing St. Francis Xavier's relics."),
        ("Fort Aguada", "Heritage", 4.5, 0, 1.5, "Evening", "17th-century Portuguese sea fort with a historic lighthouse."),
        ("Chapora Fort", "Heritage", 4.5, 0, 1.5, "Evening", "Hilltop fort offering panoramic views over Vagator Beach."),
        ("Old Goa Heritage Walk", "Heritage", 4.6, 0, 2.0, "Morning", "Guided walk through Portuguese cathedrals and convents."),
        ("Dudhsagar Falls", "Nature", 4.7, 500, 4.0, "Morning", "Four-tiered waterfall on the Mandovi River inside Mollem forest."),
        ("Salim Ali Bird Sanctuary", "Nature", 4.4, 100, 2.0, "Morning", "Mangrove island sanctuary on Chorao ideal for kayaking."),
        ("Water Sports at Calangute", "Adventure", 4.4, 1200, 2.5, "Afternoon", "Parasailing, jet skiing, and banana boat rides."),
        ("Scuba Diving at Grande Island", "Adventure", 4.6, 2500, 4.0, "Morning", "Boat trip and beginner-friendly reef diving off Goa's coast."),
        ("Anjuna Flea Market", "Shopping", 4.3, 0, 2.0, "Evening", "Vibrant market for handicrafts, jewellery, and beachwear."),
        ("Candolim Market", "Shopping", 4.2, 0, 1.5, "Evening", "Bustling street market for spices, cashews, and souvenirs."),
        ("Goan Seafood Shack Trail", "Food", 4.6, 0, 2.0, "Evening", "Coastal dining experience featuring fish curry, xacuti, and bebinca."),
    ],
    "Hyderabad": [
        ("Charminar", "Heritage", 4.6, 25, 1.5, "Morning", "16th-century monument and mosque at the heart of the Old City."),
        ("Golconda Fort", "Heritage", 4.7, 25, 3.0, "Morning", "Massive medieval fortress famous for its acoustic architecture."),
        ("Chowmahalla Palace", "Heritage", 4.6, 80, 2.0, "Afternoon", "Restored palace complex of the Nizams with grand durbar halls."),
        ("Qutb Shahi Tombs", "Heritage", 4.5, 20, 2.0, "Morning", "Domed granite tombs set in landscaped gardens near Golconda."),
        ("Salar Jung Museum", "Museum", 4.5, 50, 2.5, "Afternoon", "One of India's largest museums with global art and antiques."),
        ("Sudha Car Museum", "Museum", 4.2, 100, 1.5, "Afternoon", "Quirky museum displaying wacky handmade themed automobiles."),
        ("Birla Mandir", "Religious", 4.7, 0, 1.5, "Evening", "White marble hilltop temple overlooking Hussain Sagar Lake."),
        ("Mecca Masjid", "Religious", 4.5, 0, 1.0, "Morning", "Historic 17th-century mosque adjacent to Charminar."),
        ("Hussain Sagar Lake", "Nature", 4.3, 0, 1.5, "Evening", "Heart-shaped lake featuring a monolithic Buddha statue."),
        ("KBR National Park", "Nature", 4.5, 30, 1.5, "Morning", "Urban green reserve in Jubilee Hills popular for morning walks."),
        ("Laad Bazaar", "Shopping", 4.3, 0, 1.5, "Evening", "Historic market next to Charminar famous for lac bangles."),
        ("Shilparamam", "Shopping", 4.4, 60, 2.0, "Evening", "Arts and crafts village showcasing handlooms and pottery."),
        ("Paradise Biryani Trail", "Food", 4.5, 0, 1.5, "Evening", "Culinary stop for authentic Hyderabadi dum biryani."),
        ("Irani Chai & Osmania Biscuits", "Food", 4.6, 0, 1.0, "Morning", "Classic Old City tea-house breakfast experience."),
        ("Ramoji Film City", "Adventure", 4.5, 1350, 5.0, "Morning", "Sprawling film studio complex with rides and live shows."),
    ],
    "Bengaluru": [
        ("Lalbagh Botanical Garden", "Nature", 4.6, 30, 2.0, "Morning", "Historic 240-acre garden with a famous glasshouse."),
        ("Cubbon Park", "Nature", 4.6, 0, 2.0, "Morning", "Lush green lung space in the heart of Bengaluru."),
        ("Bannerghatta Biological Park", "Nature", 4.3, 350, 3.5, "Morning", "Wildlife reserve with safari, butterfly park, and zoo."),
        ("Bangalore Palace", "Heritage", 4.3, 230, 2.0, "Afternoon", "Tudor-style palace with ornate woodcarvings and grounds."),
        ("Tipu Sultan's Summer Palace", "Heritage", 4.3, 25, 1.5, "Morning", "18th-century teakwood palace with Indo-Islamic arches."),
        ("Visvesvaraya Industrial Museum", "Museum", 4.5, 95, 2.5, "Afternoon", "Interactive science and technology museum for all ages."),
        ("HAL Aerospace Museum", "Museum", 4.5, 50, 2.0, "Afternoon", "Aviation museum displaying vintage aircraft and simulators."),
        ("ISKCON Temple Bengaluru", "Religious", 4.7, 0, 1.5, "Evening", "Grand hilltop temple known for evening aarti and architecture."),
        ("Bull Temple Basavanagudi", "Religious", 4.6, 0, 1.0, "Morning", "Ancient Dravidian temple housing a monolithic Nandi statue."),
        ("VV Puram Food Street", "Food", 4.5, 0, 2.0, "Evening", "Bustling evening food street serving South Indian snacks."),
        ("MTR Lalbagh Breakfast", "Food", 4.6, 0, 1.0, "Morning", "Iconic heritage eatery famous for masala dosa and filter coffee."),
        ("Commercial Street", "Shopping", 4.2, 0, 2.0, "Evening", "Popular shopping district for clothing and footwear."),
        ("Chickpet Silk Market", "Shopping", 4.3, 0, 2.0, "Afternoon", "Centuries-old wholesale market for Mysore silk sarees."),
        ("Nandi Hills Sunrise Trek", "Adventure", 4.6, 50, 4.0, "Morning", "Scenic hill fortress above the clouds just outside the city."),
        ("Wonderla Amusement Park", "Adventure", 4.6, 1200, 5.0, "Afternoon", "Thrilling water and dry rides park on Mysore Road."),
    ],
    "Chennai": [
        ("Marina Beach", "Beach", 4.5, 0, 2.0, "Evening", "One of the longest urban beaches in the world, lively at sunset."),
        ("Elliot's Beach", "Beach", 4.5, 0, 2.0, "Evening", "Cleaner, quieter Besant Nagar shoreline lined with cafes."),
        ("Covelong Beach", "Beach", 4.4, 0, 2.5, "Morning", "Coastal village beach popular for surfing lessons."),
        ("Kapaleeshwarar Temple", "Religious", 4.7, 0, 1.5, "Morning", "Dravidian-style Shiva temple with a colourful gopuram."),
        ("Santhome Cathedral Basilica", "Religious", 4.6, 0, 1.0, "Morning", "Neo-Gothic church built over the tomb of St. Thomas."),
        ("Fort St. George", "Heritage", 4.3, 25, 2.0, "Morning", "First English fortress in India, now housing a museum."),
        ("Dakshinachitra", "Heritage", 4.7, 150, 3.0, "Afternoon", "Living-history museum of South Indian architecture and crafts."),
        ("Government Museum Chennai", "Museum", 4.4, 50, 2.5, "Afternoon", "Renowned for Chola bronzes and South Indian archaeology."),
        ("Vivekananda House", "Museum", 4.5, 30, 1.5, "Afternoon", "Historic seaside mansion with exhibitions on Swami Vivekananda."),
        ("Pondy Bazaar", "Shopping", 4.2, 0, 2.0, "Evening", "Bustling shopping hub in T Nagar for silks and street shopping."),
        ("Express Avenue Mall", "Shopping", 4.4, 0, 2.0, "Afternoon", "Modern shopping and entertainment complex in Royapettah."),
        ("Mylapore Filter Coffee & Tiffin", "Food", 4.6, 0, 1.5, "Morning", "Traditional South Indian breakfast and filter coffee trail."),
        ("Sowcarpet Street Food", "Food", 4.4, 0, 1.5, "Evening", "Vibrant lane famous for chaat, lassi, and murukku sandwiches."),
        ("Guindy National Park", "Nature", 4.2, 20, 2.0, "Morning", "Rare urban national park home to blackbucks and deer."),
        ("Theosophical Society Gardens", "Nature", 4.6, 0, 1.5, "Morning", "Serene riverside estate featuring a 450-year-old banyan tree."),
    ],
    "Jaipur": [
        ("Amer Fort", "Heritage", 4.8, 100, 3.0, "Morning", "Majestic hilltop fort-palace built of red sandstone and marble."),
        ("Hawa Mahal", "Heritage", 4.6, 50, 1.5, "Morning", "Iconic Palace of Winds with 953 intricately latticed windows."),
        ("Nahargarh Fort", "Heritage", 4.6, 50, 2.0, "Evening", "Aravalli ridge fort offering sweeping sunset views of Jaipur."),
        ("Jaigarh Fort", "Heritage", 4.5, 100, 2.0, "Afternoon", "Hilltop fort housing the world's largest wheeled cannon."),
        ("Jantar Mantar", "Heritage", 4.5, 50, 1.5, "Afternoon", "UNESCO astronomical observatory with giant stone instruments."),
        ("City Palace Jaipur", "Museum", 4.6, 200, 2.5, "Afternoon", "Royal residence housing museums, courtyards, and textiles."),
        ("Albert Hall Museum", "Museum", 4.6, 50, 2.0, "Evening", "Indo-Saracenic state museum illuminated beautifully at night."),
        ("Birla Mandir Jaipur", "Religious", 4.7, 0, 1.0, "Evening", "White marble temple dedicated to Lakshmi and Narayana."),
        ("Govind Dev Ji Temple", "Religious", 4.8, 0, 1.0, "Morning", "Revered Krishna temple inside the City Palace complex."),
        ("Johari Bazaar", "Shopping", 4.4, 0, 2.0, "Evening", "Traditional market for Kundan jewellery and textiles."),
        ("Bapu Bazaar", "Shopping", 4.3, 0, 2.0, "Evening", "Famous street market for mojris, block prints, and bangles."),
        ("Chokhi Dhani", "Food", 4.4, 800, 3.0, "Evening", "Rajasthani cultural village with folk dance and traditional thali."),
        ("MI Road Lassi & Kachori", "Food", 4.6, 0, 1.0, "Morning", "Iconic Jaipur breakfast stop for pyaaz kachori and kulhad lassi."),
        ("Jhalana Leopard Safari", "Adventure", 4.6, 1500, 3.0, "Morning", "Jeep safari in an urban forest reserve known for leopards."),
        ("Central Park Jaipur", "Nature", 4.5, 0, 1.5, "Morning", "Lush city park with a musical fountain and jogging track."),
    ],
    "Kochi": [
        ("Fort Kochi & Chinese Fishing Nets", "Heritage", 4.6, 0, 2.0, "Evening", "Iconic cantilevered fishing nets along the Fort Kochi shoreline."),
        ("Hill Palace Museum", "Heritage", 4.4, 30, 2.5, "Afternoon", "Former royal residence of Kochi Maharajas set in a deer park."),
        ("Bolgatty Palace", "Heritage", 4.3, 0, 1.5, "Evening", "18th-century Dutch palace on Bolgatty Island."),
        ("Mattancherry Palace", "Museum", 4.4, 10, 1.5, "Morning", "Dutch Palace featuring Kerala murals and royal artefacts."),
        ("Kerala Folklore Museum", "Museum", 4.6, 100, 2.0, "Afternoon", "Three-storey museum showcasing Kerala's performing arts and antiques."),
        ("Cherai Beach", "Beach", 4.5, 0, 2.5, "Evening", "Serene golden beach ideal for swimming and dolphin spotting."),
        ("Fort Kochi Beach", "Beach", 4.3, 0, 1.5, "Evening", "Historic walkway lined with colonial buildings and sea breeze."),
        ("Paradesi Synagogue", "Religious", 4.5, 10, 1.0, "Morning", "Oldest active synagogue in the Commonwealth with hand-painted tiles."),
        ("St. Francis Church", "Religious", 4.5, 0, 1.0, "Morning", "Oldest European church in India, built in 1503."),
        ("Jew Town & Spice Market", "Shopping", 4.4, 0, 2.0, "Afternoon", "Historic lane lined with antique shops and spice warehouses."),
        ("Broadway Market Ernakulam", "Shopping", 4.2, 0, 1.5, "Evening", "Bustling local bazaar for spices, banana chips, and textiles."),
        ("Kerala Backwaters Kayaking", "Adventure", 4.7, 900, 3.0, "Morning", "Guided kayaking through narrow palm-fringed backwater canals."),
        ("Kathakali Evening Show", "Heritage", 4.7, 400, 2.0, "Evening", "Traditional classical dance-drama performance with live percussion."),
        ("Mangalavanam Bird Sanctuary", "Nature", 4.1, 0, 1.5, "Morning", "Mangrove reserve in central Ernakulam rich in migratory birds."),
        ("Fort Kochi Seafood & Appam", "Food", 4.6, 0, 1.5, "Evening", "Freshly caught karimeen pollichathu and appam stew."),
    ],
    "Kolkata": [
        ("Victoria Memorial", "Museum", 4.7, 30, 2.5, "Morning", "Grand white-marble monument and museum set in lush gardens."),
        ("Indian Museum", "Museum", 4.5, 50, 2.5, "Afternoon", "Oldest and largest multidisciplinary museum in India."),
        ("Howrah Bridge", "Heritage", 4.6, 0, 1.0, "Evening", "Iconic cantilever bridge spanning the Hooghly River."),
        ("Marble Palace", "Heritage", 4.4, 0, 1.5, "Morning", "19th-century mansion filled with European sculptures and paintings."),
        ("Princep Ghat", "Heritage", 4.6, 0, 1.5, "Evening", "Riverside Greek-Ionic pavilion popular for sunset boat rides."),
        ("Dakshineswar Kali Temple", "Religious", 4.7, 0, 2.0, "Morning", "Historic riverside temple complex dedicated to Goddess Kali."),
        ("Kalighat Kali Temple", "Religious", 4.6, 0, 1.5, "Morning", "One of the 51 Shakti Peethas in South Kolkata."),
        ("Belur Math", "Religious", 4.8, 0, 2.0, "Afternoon", "Serene headquarters of the Ramakrishna Mission on the Hooghly."),
        ("Park Street Food Trail", "Food", 4.5, 0, 2.0, "Evening", "Iconic dining street famous for kathi rolls and bakeries."),
        ("Tiretti Bazaar Morning Breakfast", "Food", 4.4, 0, 1.5, "Morning", "Old Chinatown street breakfast of momos and bao."),
        ("New Market", "Shopping", 4.2, 0, 2.0, "Afternoon", "Victorian-era covered market for textiles, sweets, and crafts."),
        ("College Street Book Market", "Shopping", 4.6, 0, 1.5, "Afternoon", "World's largest second-hand book market with Indian Coffee House."),
        ("Eco Park New Town", "Nature", 4.6, 30, 2.5, "Evening", "480-acre urban park with a lake and themed gardens."),
        ("Botanical Garden Shibpur", "Nature", 4.4, 10, 2.0, "Morning", "Historic garden home to the Great Banyan Tree."),
        ("Science City Kolkata", "Adventure", 4.5, 100, 3.0, "Afternoon", "Interactive science centre with space theatre and cable car."),
    ],
    "Pune": [
        ("Shaniwar Wada", "Heritage", 4.4, 25, 2.0, "Morning", "Historic 18th-century fortification of the Peshwas."),
        ("Aga Khan Palace", "Heritage", 4.5, 25, 2.0, "Afternoon", "Grand palace associated with Mahatma Gandhi and freedom history."),
        ("Lal Mahal", "Heritage", 4.3, 0, 1.0, "Morning", "Reconstructed red palace where Chhatrapati Shivaji Maharaj grew up."),
        ("Sinhagad Fort", "Adventure", 4.6, 50, 3.5, "Morning", "Hilltop Maratha fort popular for trekking and valley views."),
        ("Pawna Lake Camping", "Adventure", 4.5, 1200, 4.0, "Evening", "Lakeside kayaking and sunset views in the Sahyadri hills."),
        ("Raja Dinkar Kelkar Museum", "Museum", 4.5, 100, 2.0, "Afternoon", "Fascinating collection of everyday Indian artefacts and crafts."),
        ("Darshan Museum", "Museum", 4.6, 0, 1.5, "Afternoon", "Biographical museum with immersive audiovisual exhibits."),
        ("Dagdusheth Halwai Ganpati", "Religious", 4.8, 0, 1.0, "Morning", "Revered Lord Ganesha temple in the heart of Pune."),
        ("Pataleshwar Cave Temple", "Religious", 4.5, 0, 1.0, "Morning", "8th-century rock-cut Shiva temple carved from basalt."),
        ("Osho Teerth Park", "Nature", 4.5, 0, 1.5, "Morning", "Tranquil Japanese-style zen garden along a stream."),
        ("Vetal Tekdi", "Nature", 4.6, 0, 1.5, "Morning", "Popular morning nature trail offering panoramic city views."),
        ("FC Road Food & Shopping", "Food", 4.4, 0, 2.0, "Evening", "Lively student-hub street for street food, cafes, and shopping."),
        ("Vaishali & Goodluck Cafe", "Food", 4.5, 0, 1.0, "Morning", "Iconic Pune eateries for bun maska, Irani chai, and SPDP."),
        ("Tulsi Baug", "Shopping", 4.2, 0, 1.5, "Evening", "Historic market lane for brassware, footwear, and sarees."),
        ("MG Road Camp", "Shopping", 4.3, 0, 2.0, "Evening", "Tree-lined shopping boulevard with boutiques and bakeries."),
    ],
    "Ahmedabad": [
        ("Sabarmati Ashram", "Heritage", 4.8, 0, 2.0, "Morning", "Mahatma Gandhi's peaceful riverside residence and museum."),
        ("Adalaj Stepwell", "Heritage", 4.7, 0, 1.5, "Morning", "Intricately carved five-storey 15th-century stepwell."),
        ("Sidi Saiyyed Mosque", "Heritage", 4.6, 0, 1.0, "Morning", "16th-century mosque famous for its stone latticework Tree of Life."),
        ("Bhadra Fort", "Heritage", 4.3, 0, 1.5, "Afternoon", "15th-century citadel in the historic walled city."),
        ("Calico Museum of Textiles", "Museum", 4.7, 0, 2.5, "Morning", "World-renowned museum of antique Indian textiles and weaves."),
        ("Auto World Vintage Car Museum", "Museum", 4.5, 100, 2.0, "Afternoon", "Collection of over 100 classic Rolls-Royces, Bentleys, and Cadillacs."),
        ("Akshardham Gandhinagar", "Religious", 4.8, 0, 3.0, "Evening", "Monumental pink sandstone temple with evening water show."),
        ("Hutheesing Jain Temple", "Religious", 4.6, 0, 1.0, "Morning", "19th-century white marble Jain temple with 52 shrines."),
        ("Manek Chowk Night Food", "Food", 4.6, 0, 2.0, "Evening", "Jewellery market by day that transforms into a street food haven."),
        ("Law Garden Night Market", "Shopping", 4.4, 0, 2.0, "Evening", "Vibrant evening market for Gujarati chaniya cholis and handicrafts."),
        ("Sindhi Market", "Shopping", 4.2, 0, 1.5, "Afternoon", "Traditional bazaar for bandhani textiles and dress materials."),
        ("Kankaria Lake", "Nature", 4.5, 25, 2.5, "Evening", "Circular lakefront with toy train, zoo, and promenade."),
        ("Sabarmati Riverfront", "Nature", 4.6, 0, 1.5, "Evening", "Landscaped riverside walkway ideal for cycling and sunset."),
        ("Science City Ahmedabad", "Adventure", 4.6, 150, 3.5, "Afternoon", "Large science park featuring an aquatic gallery and robotics."),
        ("Gujarati Thali Experience", "Food", 4.7, 0, 1.5, "Afternoon", "Traditional unlimited Gujarati thali with farsan and sweets."),
    ],
    "Lucknow": [
        ("Bara Imambara", "Heritage", 4.7, 50, 2.5, "Morning", "18th-century monument famous for the Bhool Bhulaiya labyrinth."),
        ("Chota Imambara", "Heritage", 4.6, 50, 1.5, "Afternoon", "Ornate monument adorned with Belgian chandeliers and calligraphy."),
        ("Rumi Darwaza", "Heritage", 4.6, 0, 0.5, "Morning", "60-foot Awadhi gateway that serves as Lucknow's emblem."),
        ("The Residency", "Heritage", 4.5, 25, 2.0, "Morning", "Historic 1857 ruins set in tranquil manicured lawns."),
        ("State Museum Lucknow", "Museum", 4.3, 20, 2.0, "Afternoon", "Oldest museum in Uttar Pradesh with Awadhi and Buddhist art."),
        ("Ambedkar Memorial Park", "Heritage", 4.6, 20, 2.0, "Evening", "Grand sandstone park with colonnades and statues."),
        ("Tunday Kababi Aminabad", "Food", 4.7, 0, 1.5, "Evening", "Legendary eatery famous for melt-in-the-mouth galouti kebabs."),
        ("Chowk Chaat & Makhan Malai", "Food", 4.6, 0, 1.5, "Morning", "Old Lucknow food trail for basket chaat and winter makhan malai."),
        ("Hazratganj Market", "Shopping", 4.4, 0, 2.0, "Evening", "Victorian-style central shopping arcade for chikankari."),
        ("Janpath Chikankari Bazaar", "Shopping", 4.3, 0, 1.5, "Afternoon", "Popular market for authentic Lucknowi chikan embroidery."),
        ("Janeshwar Mishra Park", "Nature", 4.6, 10, 2.0, "Evening", "376-acre green park with lakes and walking tracks."),
        ("Nawab Wajid Ali Shah Zoo", "Nature", 4.3, 80, 2.5, "Morning", "Historic zoological garden and botanical reserve."),
        ("Mankameshwar Mandir", "Religious", 4.7, 0, 1.0, "Morning", "Ancient Shiva temple on the banks of the Gomti River."),
        ("Jama Masjid Lucknow", "Religious", 4.5, 0, 1.0, "Morning", "19th-century mosque known for yellow sandstone domes."),
        ("Gomti Riverfront", "Nature", 4.4, 0, 1.5, "Evening", "Scenic riverside promenade with musical fountains."),
    ],
    "Indore": [
        ("Rajwada Palace", "Heritage", 4.5, 20, 1.5, "Morning", "Seven-storey Holkar palace blending Maratha and Mughal styles."),
        ("Lal Bagh Palace", "Heritage", 4.5, 20, 2.0, "Afternoon", "Opulent Holkar residence with European-style interiors."),
        ("Krishnapura Chhatris", "Heritage", 4.4, 0, 1.0, "Evening", "Riverside stone cenotaphs of the Holkar rulers."),
        ("Kanch Mandir", "Religious", 4.6, 0, 1.0, "Morning", "Jain temple whose interiors are inlaid entirely with glass."),
        ("Khajrana Ganesh Temple", "Religious", 4.8, 0, 1.5, "Morning", "Revered Lord Ganesha temple built by Ahilyabai Holkar."),
        ("Bada Ganpati Temple", "Religious", 4.6, 0, 1.0, "Morning", "Home to one of the largest Ganesha idols in the world."),
        ("Sarafa Bazaar", "Food", 4.8, 0, 2.5, "Evening", "Iconic late-night street food market for garadu and jaleba."),
        ("Chappan Dukan", "Food", 4.6, 0, 2.0, "Evening", "56-shop food street famous for poha, jalebi, and snacks."),
        ("Central Museum Indore", "Museum", 4.2, 20, 1.5, "Afternoon", "Archaeological museum showcasing Parmar sculptures."),
        ("Sitlamata Bazaar", "Shopping", 4.2, 0, 1.5, "Afternoon", "Traditional market for Maheshwari and Chanderi sarees."),
        ("Treasure Island Mall", "Shopping", 4.4, 0, 2.0, "Evening", "Popular shopping and dining hub on MG Road."),
        ("Patalpani Waterfall", "Nature", 4.4, 0, 3.0, "Morning", "300-foot waterfall surrounded by lush hills near Indore."),
        ("Ralamandal Wildlife Sanctuary", "Nature", 4.3, 50, 2.5, "Morning", "Hilltop forest reserve with trekking trails and deer."),
        ("Pipliyapala Regional Park", "Nature", 4.4, 25, 2.0, "Evening", "Lakeside park with mist fountain and amphitheatre."),
        ("Janapav Hill Trek", "Adventure", 4.5, 0, 3.5, "Morning", "Highest peak in the Malwa plateau with scenic views."),
    ],
    "Varanasi": [
        ("Kashi Vishwanath Temple", "Religious", 4.9, 0, 2.0, "Morning", "One of the twelve Jyotirlingas, newly linked to the Ganga."),
        ("Dashashwamedh Ghat", "Religious", 4.8, 0, 2.0, "Evening", "Main ghat famous for the grand evening Ganga Aarti."),
        ("Assi Ghat", "Religious", 4.7, 0, 1.5, "Morning", "Southernmost ghat known for Subah-e-Banaras morning aarti."),
        ("Sankat Mochan Hanuman Temple", "Religious", 4.8, 0, 1.5, "Morning", "Revered temple founded by poet-saint Tulsidas."),
        ("Sarnath", "Heritage", 4.7, 25, 3.0, "Morning", "Sacred Buddhist site where Gautama Buddha gave his first sermon."),
        ("Ramnagar Fort", "Heritage", 4.3, 20, 2.0, "Afternoon", "18th-century sandstone fort and museum on the eastern bank."),
        ("Manikarnika Ghat", "Heritage", 4.6, 0, 1.0, "Evening", "Ancient sacred ghat along the Ganga."),
        ("Sarnath Archaeological Museum", "Museum", 4.6, 10, 1.5, "Afternoon", "Houses the original Lion Capital of Ashoka."),
        ("Bharat Kala Bhavan Museum", "Museum", 4.5, 20, 2.0, "Afternoon", "BHU museum displaying miniature paintings and sculptures."),
        ("Ganga Sunrise Boat Ride", "Adventure", 4.9, 300, 2.0, "Morning", "Rowboat ride along the 84 ghats at sunrise."),
        ("Godowlia Market", "Shopping", 4.3, 0, 2.0, "Evening", "Bustling lane for Banarasi silk sarees and brassware."),
        ("Thatheri Bazaar", "Shopping", 4.2, 0, 1.5, "Afternoon", "Traditional market for copperware and wooden toys."),
        ("Kachori Gali & Lassi", "Food", 4.6, 0, 1.5, "Morning", "Narrow lanes serving crispy kachori sabzi and malaiyo."),
        ("Banarasi Paan & Chaat", "Food", 4.5, 0, 1.0, "Evening", "Evening tasting of tamatar chaat and authentic Banarasi paan."),
        ("BHU Campus Walk", "Nature", 4.7, 0, 1.5, "Morning", "Tree-lined university campus with New Vishwanath Temple."),
    ],
    "Udaipur": [
        ("City Palace Udaipur", "Heritage", 4.8, 300, 3.0, "Morning", "Grand lakeside palace complex of courtyards and museums."),
        ("Lake Pichola Boat Ride", "Nature", 4.8, 400, 1.5, "Evening", "Scenic boat cruise past Jag Mandir and Lake Palace."),
        ("Sajjangarh Monsoon Palace", "Heritage", 4.5, 110, 2.0, "Evening", "Hilltop palace offering panoramic sunset views over lakes."),
        ("Bagore Ki Haveli", "Museum", 4.6, 100, 2.0, "Evening", "18th-century haveli hosting evening Rajasthani folk dance."),
        ("Vintage Car Museum Udaipur", "Museum", 4.3, 400, 1.5, "Afternoon", "Royal collection of classic Rolls-Royces and Cadillacs."),
        ("Jagdish Temple", "Religious", 4.8, 0, 1.0, "Morning", "17th-century Indo-Aryan temple dedicated to Lord Vishnu."),
        ("Eklingji Temple", "Religious", 4.7, 0, 2.0, "Morning", "Ancient 108-shrine Shiva temple complex north of Udaipur."),
        ("Saheliyon Ki Bari", "Nature", 4.5, 20, 1.5, "Morning", "Historic courtyard garden with marble fountains and lotus pools."),
        ("Fateh Sagar Lake", "Nature", 4.7, 0, 2.0, "Evening", "Picturesque artificial lake with Nehru Garden island."),
        ("Ambrai Ghat", "Heritage", 4.8, 0, 1.5, "Evening", "Waterfront ghat with the best lit view of City Palace."),
        ("Hathi Pol Bazaar", "Shopping", 4.4, 0, 2.0, "Evening", "Market famous for Pichwai paintings and Rajasthani crafts."),
        ("Bapu Bazaar Udaipur", "Shopping", 4.3, 0, 1.5, "Afternoon", "Local market for bandhani, leather journals, and spices."),
        ("Dal Baati Churma Trail", "Food", 4.6, 0, 1.5, "Evening", "Traditional Mewari dinner overlooking Lake Pichola."),
        ("Karni Mata Ropeway", "Adventure", 4.6, 120, 1.5, "Evening", "Cable car ride to Machla Magra hill for city views."),
        ("Badi Lake & Bahubali Hills", "Nature", 4.7, 0, 2.0, "Morning", "Quiet freshwater lake and short hike with valley views."),
    ],
    "Thiruvananthapuram": [
        ("Padmanabhaswamy Temple", "Religious", 4.9, 0, 2.0, "Morning", "Iconic Dravidian temple famous for its towering gopuram."),
        ("Attukal Bhagavathy Temple", "Religious", 4.7, 0, 1.0, "Morning", "Renowned shrine known for the annual Pongala festival."),
        ("Kovalam Beach", "Beach", 4.6, 0, 2.5, "Evening", "Crescent beach with lighthouse, calm waters, and cafes."),
        ("Varkala Cliff & Beach", "Beach", 4.8, 0, 3.5, "Evening", "Dramatic red laterite cliffs overlooking the Arabian Sea."),
        ("Shanghumugham Beach", "Beach", 4.4, 0, 1.5, "Evening", "Quiet city beach featuring a giant mermaid sculpture."),
        ("Napier Museum", "Museum", 4.5, 20, 2.0, "Afternoon", "19th-century Indo-Saracenic museum with bronze idols."),
        ("Kuthiramalika Palace", "Heritage", 4.6, 50, 1.5, "Morning", "Travancore wooden palace famed for 122 carved horse brackets."),
        ("Kanakakunnu Palace", "Heritage", 4.5, 0, 1.5, "Evening", "Historic hilltop palace hosting cultural events and gardens."),
        ("Poovar Island Backwaters", "Nature", 4.6, 500, 3.0, "Morning", "Estuary where river, lake, and sea meet golden sand."),
        ("Neyyar Wildlife Sanctuary", "Nature", 4.4, 250, 3.5, "Morning", "Forested reserve with dam, boating, and lion safari."),
        ("Magic Planet Theme Park", "Adventure", 4.5, 500, 3.0, "Afternoon", "Unique magic-themed park at Kinfra Film and Video Park."),
        ("Chalai Bazaar", "Shopping", 4.3, 0, 1.5, "Morning", "Historic market street for spices, kasavu sarees, and bananas."),
        ("MG Road Craft Emporium", "Shopping", 4.2, 0, 1.5, "Afternoon", "Government emporium for Kerala handicrafts and coir."),
        ("Kerala Sadya & Seafood", "Food", 4.7, 0, 1.5, "Afternoon", "Traditional banana-leaf sadya and coastal fish curry."),
        ("Vizhinjam Marine Aquarium", "Museum", 4.2, 50, 1.0, "Afternoon", "Compact marine aquarium near Kovalam showcasing reef fish."),
    ],
}


def generate_places() -> list[dict]:
    places = []
    idx = 1
    for city in CITIES:
        for name, cat, rating, fee, dur, best_time, desc in PLACES_BY_CITY[city]:
            places.append({
                "id": f"PL{idx:03d}",
                "name": name,
                "city": city,
                "category": cat,
                "rating": rating,
                "entry_fee_inr": fee,
                "duration_hours": dur,
                "best_time": best_time,
                "description": desc,
            })
            idx += 1
    return places


def main() -> None:
    rng = random.Random(42)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    flights = generate_flights(rng)
    hotels = generate_hotels(rng)
    places = generate_places()

    (DATA_DIR / "flights.json").write_text(json.dumps(flights, indent=2), encoding="utf-8")
    (DATA_DIR / "hotels.json").write_text(json.dumps(hotels, indent=2), encoding="utf-8")
    (DATA_DIR / "places.json").write_text(json.dumps(places, indent=2), encoding="utf-8")

    print(f"Generated {len(flights)} flights, {len(hotels)} hotels, {len(places)} places across {len(CITIES)} cities.")


if __name__ == "__main__":
    main()
