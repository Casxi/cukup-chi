#!/usr/bin/env python3
"""
Script to seed the DynamoDB table with comprehensive icon data
Run this after deploying the AWS infrastructure
"""

import json
import requests
import sys

# Comprehensive icon mappings with all missing icons added
ICON_DATA = [
    # Categories
    {"type": "categories", "name": "Beef", "icon": "🥩"},
    {"type": "categories", "name": "Chicken", "icon": "🍗"},
    {"type": "categories", "name": "Dessert", "icon": "🍰"},
    {"type": "categories", "name": "Pasta", "icon": "🍝"},
    {"type": "categories", "name": "Pork", "icon": "🥓"},
    {"type": "categories", "name": "Seafood", "icon": "🦐"},
    {"type": "categories", "name": "Vegetarian", "icon": "🥗"},
    {"type": "categories", "name": "Vegan", "icon": "🌿"},
    {"type": "categories", "name": "Breakfast", "icon": "🍳"},
    {"type": "categories", "name": "Miscellaneous", "icon": "🍽️"},
    {"type": "categories", "name": "Lamb", "icon": "🐑"},
    {"type": "categories", "name": "Goat", "icon": "🐐"},
    {"type": "categories", "name": "Side", "icon": "🥔"},
    {"type": "categories", "name": "Starter", "icon": "🥗"},
    {"type": "categories", "name": "Soup", "icon": "🍲"},
    {"type": "categories", "name": "Salad", "icon": "🥙"},
    {"type": "categories", "name": "Snack", "icon": "🍿"},
    {"type": "categories", "name": "Beverage", "icon": "🥤"},
    {"type": "categories", "name": "Sauce", "icon": "🍯"},
    {"type": "categories", "name": "Bread", "icon": "🍞"},
    
    # Areas/Cuisines
    {"type": "areas", "name": "Chinese", "icon": "🥡"},
    {"type": "areas", "name": "American", "icon": "🍔"},
    {"type": "areas", "name": "British", "icon": "🇬🇧"},
    {"type": "areas", "name": "Canadian", "icon": "🍁"},
    {"type": "areas", "name": "Italian", "icon": "🍕"},
    {"type": "areas", "name": "Mexican", "icon": "🌮"},
    {"type": "areas", "name": "Thai", "icon": "🍜"},
    {"type": "areas", "name": "Japanese", "icon": "🍱"},
    {"type": "areas", "name": "French", "icon": "🥖"},
    {"type": "areas", "name": "Indian", "icon": "🍛"},
    {"type": "areas", "name": "Spanish", "icon": "🥘"},
    {"type": "areas", "name": "Greek", "icon": "🧀"},
    {"type": "areas", "name": "German", "icon": "🥨"},
    {"type": "areas", "name": "Turkish", "icon": "🥙"},
    {"type": "areas", "name": "Lebanese", "icon": "🥙"},
    {"type": "areas", "name": "Jamaican", "icon": "🌶️"},
    {"type": "areas", "name": "Vietnamese", "icon": "🍜"},
    {"type": "areas", "name": "Korean", "icon": "🍜"},
    {"type": "areas", "name": "Moroccan", "icon": "🥘"},
    {"type": "areas", "name": "Ethiopian", "icon": "🍽️"},
    {"type": "areas", "name": "Brazilian", "icon": "🍖"},
    {"type": "areas", "name": "Peruvian", "icon": "🐟"},
    {"type": "areas", "name": "Argentinian", "icon": "🥩"},
    {"type": "areas", "name": "Russian", "icon": "🥟"},
    {"type": "areas", "name": "Polish", "icon": "🥟"},
    {"type": "areas", "name": "Dutch", "icon": "🧀"},
    {"type": "areas", "name": "Swedish", "icon": "🐟"},
    {"type": "areas", "name": "Norwegian", "icon": "🐟"},
    {"type": "areas", "name": "Finnish", "icon": "🐟"},
    {"type": "areas", "name": "Portuguese", "icon": "🐟"},
    {"type": "areas", "name": "Croatian", "icon": "🐟"},
    {"type": "areas", "name": "Serbian", "icon": "🥩"},
    {"type": "areas", "name": "Bulgarian", "icon": "🥛"},
    {"type": "areas", "name": "Romanian", "icon": "🥩"},
    {"type": "areas", "name": "Hungarian", "icon": "🥩"},
    {"type": "areas", "name": "Czech", "icon": "🍺"},
    {"type": "areas", "name": "Slovak", "icon": "🥩"},
    {"type": "areas", "name": "Austrian", "icon": "🥨"},
    {"type": "areas", "name": "Swiss", "icon": "🧀"},
    {"type": "areas", "name": "Belgian", "icon": "🍟"},
    {"type": "areas", "name": "Irish", "icon": "🍺"},
    {"type": "areas", "name": "Welsh", "icon": "🧀"},
    {"type": "areas", "name": "Scottish", "icon": "🥩"},
    {"type": "areas", "name": "Australian", "icon": "🦘"},
    {"type": "areas", "name": "New Zealand", "icon": "🥝"},
    {"type": "areas", "name": "South African", "icon": "🍖"},
    {"type": "areas", "name": "Egyptian", "icon": "🥙"},
    {"type": "areas", "name": "Israeli", "icon": "🥙"},
    {"type": "areas", "name": "Iranian", "icon": "🍚"},
    {"type": "areas", "name": "Iraqi", "icon": "🍚"},
    {"type": "areas", "name": "Syrian", "icon": "🥙"},
    {"type": "areas", "name": "Jordanian", "icon": "🥙"},
    {"type": "areas", "name": "Saudi Arabian", "icon": "🍚"},
    {"type": "areas", "name": "Emirati", "icon": "🍚"},
    {"type": "areas", "name": "Pakistani", "icon": "🍛"},
    {"type": "areas", "name": "Bangladeshi", "icon": "🍛"},
    {"type": "areas", "name": "Sri Lankan", "icon": "🍛"},
    {"type": "areas", "name": "Nepalese", "icon": "🍛"},
    {"type": "areas", "name": "Afghan", "icon": "🍚"},
    {"type": "areas", "name": "Mongolian", "icon": "🥩"},
    {"type": "areas", "name": "Filipino", "icon": "🍚"},
    {"type": "areas", "name": "Indonesian", "icon": "🍚"},
    {"type": "areas", "name": "Malaysian", "icon": "🍚"},
    {"type": "areas", "name": "Singaporean", "icon": "🍚"},
    {"type": "areas", "name": "Cambodian", "icon": "🍜"},
    {"type": "areas", "name": "Laotian", "icon": "🍜"},
    {"type": "areas", "name": "Myanmar", "icon": "🍜"},
    {"type": "areas", "name": "Tibetan", "icon": "🍜"},
    {"type": "areas", "name": "Nepalese", "icon": "🍛"},
]

def seed_icons(api_gateway_url: str):
    """Seed the DynamoDB table with icon data"""
    url = f"{api_gateway_url}/icons"
    
    payload = {
        "action": "seed",
        "icons": ICON_DATA
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        print(f"✅ Successfully seeded {len(ICON_DATA)} icons")
        print(f"Response: {result}")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error seeding icons: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response: {e.response.text}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python seed_icons.py <API_GATEWAY_URL>")
        print("Example: python seed_icons.py https://abc123.execute-api.us-east-1.amazonaws.com/prod")
        sys.exit(1)
    
    api_gateway_url = sys.argv[1]
    seed_icons(api_gateway_url)
