import json

categories = [
    # Top Level
    {"id": "gid://shopify/TaxonomyCategory/hg", "name": "Home & Garden", "parent": None, "path": "Home & Garden"},
    
    # Second Level
    {"id": "gid://shopify/TaxonomyCategory/hg-1", "name": "Furniture", "parent": "gid://shopify/TaxonomyCategory/hg", "path": "Home & Garden > Furniture"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2", "name": "Lighting", "parent": "gid://shopify/TaxonomyCategory/hg", "path": "Home & Garden > Lighting"},
    {"id": "gid://shopify/TaxonomyCategory/hg-3", "name": "Decor", "parent": "gid://shopify/TaxonomyCategory/hg", "path": "Home & Garden > Decor"},
    {"id": "gid://shopify/TaxonomyCategory/hg-4", "name": "Bathroom Accessories", "parent": "gid://shopify/TaxonomyCategory/hg", "path": "Home & Garden > Bathroom Accessories"},

    # Furniture Subcategories (Level 3)
    {"id": "gid://shopify/TaxonomyCategory/hg-1-1", "name": "Sofas & Couches", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Sofas & Couches"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-2", "name": "Sectional Sofas", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Sectional Sofas"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-3", "name": "Armchairs & Accent Chairs", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Armchairs & Accent Chairs"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-4", "name": "Daybeds & Loungers", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Daybeds & Loungers"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-5", "name": "Dining Chairs", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Dining Chairs"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-6", "name": "Bar & Counter Stools", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Bar & Counter Stools"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-7", "name": "Benches & Stools", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Benches & Stools"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-8", "name": "Office Chairs", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Office Chairs"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-9", "name": "Desks & Computer Desks", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Desks & Computer Desks"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-10", "name": "Kitchen & Dining Sets", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Kitchen & Dining Sets"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-11", "name": "Kitchen & Dining Tables", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Kitchen & Dining Tables"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-12", "name": "Coffee Tables", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Coffee Tables"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-13", "name": "End & Side Tables", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > End & Side Tables"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-14", "name": "Console & Accent Tables", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Console & Accent Tables"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-15", "name": "Bathroom Vanities", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Bathroom Vanities"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-16", "name": "Bedroom Furniture Sets", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Bedroom Furniture Sets"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-17", "name": "Beds & Bed Frames", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Beds & Bed Frames"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-18", "name": "Nightstands", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Nightstands"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-19", "name": "Dressers & Chests", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Dressers & Chests"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-20", "name": "Cabinets & Sideboards", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Cabinets & Sideboards"},
    
    # Outdoor Furniture Subcategories
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21", "name": "Outdoor Furniture", "parent": "gid://shopify/TaxonomyCategory/hg-1", "path": "Home & Garden > Furniture > Outdoor Furniture"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-1", "name": "Outdoor Dining Sets", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Dining Sets"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-2", "name": "Outdoor Sofas & Sectionals", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Sofas & Sectionals"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-3", "name": "Outdoor Chairs & Seating", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Chairs & Seating"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-4", "name": "Outdoor Tables", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Tables"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-5", "name": "Outdoor Loungers & Daybeds", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Loungers & Daybeds"},
    {"id": "gid://shopify/TaxonomyCategory/hg-1-21-6", "name": "Outdoor Benches", "parent": "gid://shopify/TaxonomyCategory/hg-1-21", "path": "Home & Garden > Furniture > Outdoor Furniture > Outdoor Benches"},

    # Lighting Subcategories
    {"id": "gid://shopify/TaxonomyCategory/hg-2-1", "name": "Lamps", "parent": "gid://shopify/TaxonomyCategory/hg-2", "path": "Home & Garden > Lighting > Lamps"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2-1-1", "name": "Table Lamps", "parent": "gid://shopify/TaxonomyCategory/hg-2-1", "path": "Home & Garden > Lighting > Lamps > Table Lamps"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2-1-2", "name": "Floor Lamps", "parent": "gid://shopify/TaxonomyCategory/hg-2-1", "path": "Home & Garden > Lighting > Lamps > Floor Lamps"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2-2", "name": "Ceiling Lights & Chandeliers", "parent": "gid://shopify/TaxonomyCategory/hg-2", "path": "Home & Garden > Lighting > Ceiling Lights & Chandeliers"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2-3", "name": "Pendant Lights", "parent": "gid://shopify/TaxonomyCategory/hg-2", "path": "Home & Garden > Lighting > Pendant Lights"},
    {"id": "gid://shopify/TaxonomyCategory/hg-2-4", "name": "Wall Lights & Sconces", "parent": "gid://shopify/TaxonomyCategory/hg-2", "path": "Home & Garden > Lighting > Wall Lights & Sconces"},

    # Decor Subcategories
    {"id": "gid://shopify/TaxonomyCategory/hg-3-1", "name": "Throw Pillows & Cushions", "parent": "gid://shopify/TaxonomyCategory/hg-3", "path": "Home & Garden > Decor > Throw Pillows & Cushions"},
    {"id": "gid://shopify/TaxonomyCategory/hg-3-2", "name": "Rugs & Mats", "parent": "gid://shopify/TaxonomyCategory/hg-3", "path": "Home & Garden > Decor > Rugs & Mats"},
    {"id": "gid://shopify/TaxonomyCategory/hg-3-3", "name": "Mirrors", "parent": "gid://shopify/TaxonomyCategory/hg-3", "path": "Home & Garden > Decor > Mirrors"},
    {"id": "gid://shopify/TaxonomyCategory/hg-3-4", "name": "Wall Art & Accents", "parent": "gid://shopify/TaxonomyCategory/hg-3", "path": "Home & Garden > Decor > Wall Art & Accents"},
]

# Standard attributes and values to populate
colors = ["White", "Black", "Brown", "Gray", "Blue", "Green", "Red", "Gold", "Walnut", "Teak", "Charcoal", "Beige", "Silver", "Navy", "Yellow", "Orange", "Pink", "Natural", "Espresso", "Cream", "Cognac", "Tan"]
materials = ["Wood", "Solid Wood", "Engineered Wood", "Teak", "Metal", "Aluminum", "Steel", "Stainless Steel", "Leather", "Faux Leather", "Velvet", "Fabric", "Linen", "Polyester", "Rattan", "Wicker", "Glass", "Tempered Glass", "Marble", "Boucle", "Plastic", "Polypropylene"]
room_types = ["Living Room", "Dining Room", "Bedroom", "Home Office", "Outdoor / Patio", "Bathroom", "Entryway / Hallway"]
assembly_options = ["Yes", "No", "Partial Assembly"]

attributes = [
    {"name": "Color", "values": colors},
    {"name": "Material", "values": materials},
    {"name": "Room Type", "values": room_types},
    {"name": "Assembly Required", "values": assembly_options}
]

fixture = {
    "categories": categories,
    "attributes": attributes
}

with open("taxonomy/fixtures/shopify_taxonomy_fixture.json", "w") as f:
    json.dump(fixture, f, indent=2)

print(f"Generated fixture with {len(categories)} categories and {len(attributes)} standard attributes.")
