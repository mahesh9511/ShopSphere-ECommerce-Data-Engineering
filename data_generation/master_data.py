"""Reference and master data: categories, locations, sellers, products, customers, campaigns."""
import numpy as np
import pandas as pd

from config import COUNTS, HISTORY_END, faker_for, ids, later_times, random_times, rng_for

# country: (region, share of customers, 20 cities written as City|State)
GEO = {
    "India": ("Asia", .28, "Mumbai|Maharashtra,Delhi|Delhi,Bengaluru|Karnataka,Hyderabad|Telangana,Chennai|Tamil Nadu,Pune|Maharashtra,Kolkata|West Bengal,Ahmedabad|Gujarat,Jaipur|Rajasthan,Lucknow|Uttar Pradesh,Nagpur|Maharashtra,Indore|Madhya Pradesh,Bhopal|Madhya Pradesh,Surat|Gujarat,Kochi|Kerala,Visakhapatnam|Andhra Pradesh,Patna|Bihar,Chandigarh|Chandigarh,Coimbatore|Tamil Nadu,Nashik|Maharashtra"),
    "United States": ("North America", .24, "New York|New York,Los Angeles|California,Chicago|Illinois,Houston|Texas,Phoenix|Arizona,Philadelphia|Pennsylvania,San Antonio|Texas,San Diego|California,Dallas|Texas,San Jose|California,Austin|Texas,Jacksonville|Florida,Columbus|Ohio,Charlotte|North Carolina,Seattle|Washington,Denver|Colorado,Boston|Massachusetts,Nashville|Tennessee,Portland|Oregon,Atlanta|Georgia"),
    "United Kingdom": ("Europe", .10, "London|England,Birmingham|England,Manchester|England,Leeds|England,Liverpool|England,Bristol|England,Sheffield|England,Newcastle|England,Nottingham|England,Leicester|England,Southampton|England,Oxford|England,Cambridge|England,Brighton|England,York|England,Glasgow|Scotland,Edinburgh|Scotland,Aberdeen|Scotland,Cardiff|Wales,Belfast|Northern Ireland"),
    "Germany": ("Europe", .08, "Berlin|Berlin,Hamburg|Hamburg,Munich|Bavaria,Cologne|North Rhine-Westphalia,Frankfurt|Hesse,Stuttgart|Baden-Wurttemberg,Dusseldorf|North Rhine-Westphalia,Leipzig|Saxony,Dortmund|North Rhine-Westphalia,Essen|North Rhine-Westphalia,Bremen|Bremen,Dresden|Saxony,Hanover|Lower Saxony,Nuremberg|Bavaria,Duisburg|North Rhine-Westphalia,Bochum|North Rhine-Westphalia,Bonn|North Rhine-Westphalia,Mannheim|Baden-Wurttemberg,Karlsruhe|Baden-Wurttemberg,Augsburg|Bavaria"),
    "Canada": ("North America", .07, "Toronto|Ontario,Montreal|Quebec,Vancouver|British Columbia,Calgary|Alberta,Edmonton|Alberta,Ottawa|Ontario,Winnipeg|Manitoba,Quebec City|Quebec,Hamilton|Ontario,Kitchener|Ontario,London|Ontario,Victoria|British Columbia,Halifax|Nova Scotia,Oshawa|Ontario,Windsor|Ontario,Saskatoon|Saskatchewan,Regina|Saskatchewan,Barrie|Ontario,Kelowna|British Columbia,Moncton|New Brunswick"),
    "Australia": ("Oceania", .06, "Sydney|New South Wales,Melbourne|Victoria,Brisbane|Queensland,Perth|Western Australia,Adelaide|South Australia,Gold Coast|Queensland,Newcastle|New South Wales,Canberra|Australian Capital Territory,Wollongong|New South Wales,Hobart|Tasmania,Geelong|Victoria,Townsville|Queensland,Cairns|Queensland,Darwin|Northern Territory,Toowoomba|Queensland,Ballarat|Victoria,Bendigo|Victoria,Launceston|Tasmania,Mackay|Queensland,Bunbury|Western Australia"),
    "France": ("Europe", .05, "Paris|Ile-de-France,Marseille|Provence-Alpes-Cote d'Azur,Lyon|Auvergne-Rhone-Alpes,Toulouse|Occitanie,Nice|Provence-Alpes-Cote d'Azur,Nantes|Pays de la Loire,Montpellier|Occitanie,Strasbourg|Grand Est,Bordeaux|Nouvelle-Aquitaine,Lille|Hauts-de-France,Rennes|Brittany,Reims|Grand Est,Toulon|Provence-Alpes-Cote d'Azur,Grenoble|Auvergne-Rhone-Alpes,Dijon|Bourgogne-Franche-Comte,Angers|Pays de la Loire,Nimes|Occitanie,Le Havre|Normandy,Saint-Etienne|Auvergne-Rhone-Alpes,Tours|Centre-Val de Loire"),
    "Brazil": ("South America", .05, "Sao Paulo|Sao Paulo,Rio de Janeiro|Rio de Janeiro,Brasilia|Federal District,Salvador|Bahia,Fortaleza|Ceara,Belo Horizonte|Minas Gerais,Manaus|Amazonas,Curitiba|Parana,Recife|Pernambuco,Goiania|Goias,Belem|Para,Porto Alegre|Rio Grande do Sul,Guarulhos|Sao Paulo,Campinas|Sao Paulo,Sao Luis|Maranhao,Maceio|Alagoas,Natal|Rio Grande do Norte,Teresina|Piaui,Joao Pessoa|Paraiba,Florianopolis|Santa Catarina"),
    "Japan": ("Asia", .04, "Tokyo|Tokyo,Yokohama|Kanagawa,Osaka|Osaka,Nagoya|Aichi,Sapporo|Hokkaido,Fukuoka|Fukuoka,Kobe|Hyogo,Kyoto|Kyoto,Kawasaki|Kanagawa,Saitama|Saitama,Hiroshima|Hiroshima,Sendai|Miyagi,Chiba|Chiba,Kitakyushu|Fukuoka,Sakai|Osaka,Niigata|Niigata,Hamamatsu|Shizuoka,Kumamoto|Kumamoto,Okayama|Okayama,Shizuoka|Shizuoka"),
    "Spain": ("Europe", .03, "Madrid|Madrid,Barcelona|Catalonia,Valencia|Valencia,Seville|Andalusia,Zaragoza|Aragon,Malaga|Andalusia,Murcia|Murcia,Palma|Balearic Islands,Las Palmas|Canary Islands,Bilbao|Basque Country,Alicante|Valencia,Cordoba|Andalusia,Valladolid|Castile and Leon,Vigo|Galicia,Gijon|Asturias,Vitoria|Basque Country,A Coruna|Galicia,Granada|Andalusia,Elche|Valencia,Oviedo|Asturias"),
}

# category: (low price, high price, subcategories)
CATALOG = {
    "Electronics": (20, 900, ["Smartphones", "Laptops", "Headphones", "Cameras", "Wearables"]),
    "Fashion": (8, 150, ["Men Clothing", "Women Clothing", "Footwear", "Bags", "Watches"]),
    "Home and Kitchen": (10, 300, ["Cookware", "Furniture", "Home Decor", "Bedding", "Small Appliances"]),
    "Beauty": (4, 90, ["Skincare", "Haircare", "Makeup", "Fragrance", "Grooming"]),
    "Sports": (8, 350, ["Fitness", "Cycling", "Outdoor", "Team Sports", "Yoga"]),
    "Books": (5, 60, ["Fiction", "Non-fiction", "Academic", "Children Books", "Comics"]),
    "Toys": (6, 120, ["Educational Toys", "Action Figures", "Board Games", "Puzzles", "Soft Toys"]),
    "Grocery": (2, 40, ["Snacks", "Beverages", "Staples", "Breakfast Foods", "Organic"]),
}


def build_categories() -> pd.DataFrame:
    rows = [(cat, sub) for cat, (_, _, subs) in CATALOG.items() for sub in subs]
    df = pd.DataFrame(rows, columns=["category_name", "subcategory_name"])
    df.insert(0, "category_id", ids("CAT", len(df), 3))
    df["updated_at"] = pd.Timestamp("2024-01-01")
    return df


def build_locations() -> pd.DataFrame:
    rows = []
    for country, (region, _, cities) in GEO.items():
        for item in cities.split(","):
            city, state = item.split("|")
            rows.append((city, state, country, region))
    df = pd.DataFrame(rows, columns=["city", "state", "country", "region"])
    df.insert(0, "location_id", ids("LOC", len(df), 4))
    df["updated_at"] = pd.Timestamp("2024-01-01")
    return df


def location_weights(locations: pd.DataFrame) -> np.ndarray:
    """Bigger markets and the first-listed (larger) cities get more people."""
    country_weight = locations["country"].map({c: v[1] for c, v in GEO.items()}).to_numpy()
    rank = locations.groupby("country").cumcount().to_numpy()
    weight = country_weight / np.sqrt(rank + 1)
    return weight / weight.sum()


def build_sellers(locations: pd.DataFrame) -> pd.DataFrame:
    n = COUNTS["sellers"]
    rng, fake = rng_for(1), faker_for(1)
    created = random_times(rng, "2023-01-01", "2023-12-31", n)
    names = [f"{fake.last_name()} {rng.choice(['Traders', 'Retail', 'Stores', 'Supply Co', 'Mart'])}"
             for _ in range(n)]
    return pd.DataFrame({
        "seller_id": ids("SEL", n, 4),
        "seller_name": names,
        "location_id": rng.choice(locations["location_id"], n, p=location_weights(locations)),
        "seller_tier": rng.choice(["Bronze", "Silver", "Gold"], n, p=[.5, .35, .15]),
        "seller_rating": rng.uniform(3.0, 5.0, n).round(1),
        "created_at": created,
        "updated_at": later_times(rng, created, .10),
    })


def build_products(categories: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
    n = COUNTS["products"]
    rng, fake = rng_for(2), faker_for(2)
    cat = categories.iloc[rng.integers(0, len(categories), n)].reset_index(drop=True)
    low = cat["category_name"].map({k: v[0] for k, v in CATALOG.items()}).to_numpy()
    high = cat["category_name"].map({k: v[1] for k, v in CATALOG.items()}).to_numpy()
    # skew towards cheaper items
    list_price = (low + (high - low) * rng.beta(1.5, 4, n)).round(2)
    cost_price = (list_price * rng.uniform(.50, .80, n)).round(2)
    brands = [fake.last_name() for _ in range(80)]
    brand = rng.choice(brands, n)
    created = random_times(rng, "2024-01-01", "2024-11-30", n)
    return pd.DataFrame({
        "product_id": ids("PRD", n, 5),
        "product_name": [f"{b} {s} {i:04d}" for i, (b, s) in enumerate(zip(brand, cat["subcategory_name"]), 1)],
        "brand": brand,
        "category_id": cat["category_id"],
        "seller_id": rng.choice(sellers["seller_id"], n),
        "cost_price": cost_price,
        "list_price": list_price,
        "product_status": rng.choice(["Active", "Discontinued"], n, p=[.95, .05]),
        "created_at": created,
        "updated_at": later_times(rng, created, .15),
    })


def build_customers(locations: pd.DataFrame) -> pd.DataFrame:
    n = COUNTS["customers"]
    rng, fake = rng_for(3), faker_for(3)
    first = [fake.first_name() for _ in range(n)]
    last = [fake.last_name() for _ in range(n)]
    created = random_times(rng, "2024-06-01", HISTORY_END, n).sort_values(ignore_index=True)
    birth = random_times(rng, "1955-01-01", "2006-05-31", n).dt.strftime("%Y-%m-%d")
    return pd.DataFrame({
        "customer_id": ids("CUS", n, 6),
        "first_name": first,
        "last_name": last,
        # example.com is reserved for testing, so no real inbox can be hit
        "email": [f"{f}.{l}{i}@example.com".lower() for i, (f, l) in enumerate(zip(first, last), 1)],
        "phone": [f"000-{x:07d}" for x in rng.integers(0, 10_000_000, n)],
        "date_of_birth": birth,
        "location_id": rng.choice(locations["location_id"], n, p=location_weights(locations)),
        "signup_channel": rng.choice(["Web", "Mobile App", "Referral", "Marketplace"], n, p=[.40, .38, .12, .10]),
        "loyalty_tier": rng.choice(["Standard", "Silver", "Gold", "Platinum"], n, p=[.65, .20, .11, .04]),
        "created_at": created,
        "updated_at": later_times(rng, created, .20),
    })


def build_campaigns() -> pd.DataFrame:
    n = COUNTS["marketing_campaigns"]
    rng = rng_for(4)
    start = random_times(rng, "2024-12-01", "2026-10-31", n).dt.normalize().sort_values(ignore_index=True)
    end = (start + pd.to_timedelta(rng.integers(7, 31, n), unit="D"))
    channel = rng.choice(["Email", "Search Ads", "Social Media", "Display Ads", "Affiliate"], n)
    budget = rng.integers(2, 41, n) * 500.0
    created = start - pd.to_timedelta(rng.integers(3, 15, n), unit="D")
    return pd.DataFrame({
        "campaign_id": ids("CMP", n, 3),
        "campaign_name": [f"{c} {s:%b %Y} #{i:02d}" for i, (c, s) in enumerate(zip(channel, start), 1)],
        "channel": channel,
        "start_date": start.dt.strftime("%Y-%m-%d"),
        "end_date": end.dt.strftime("%Y-%m-%d"),
        "budget": budget,
        "actual_spend": (budget * rng.uniform(.70, 1.05, n)).round(2),
        "created_at": created,
        "updated_at": created,
    })
