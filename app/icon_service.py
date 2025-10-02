"""
AWS-powered icon service client
"""
import os
import httpx
from typing import List, Dict, Optional

class IconService:
    def __init__(self, api_base_url: Optional[str] = None):
        self.api_base_url = api_base_url or os.getenv("ICON_SERVICE_URL", "https://b6qen1jos2.execute-api.us-west-2.amazonaws.com/prod")
        self._cache = {}
    
    async def get_icons(self, icon_type: str) -> List[Dict[str, str]]:
        """
        Get icons for a specific type (categories or areas)
        """
        # Check cache first
        if icon_type in self._cache:
            return self._cache[icon_type]
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_base_url}/icons/{icon_type}")
                response.raise_for_status()
                data = response.json()
                icons = data.get("icons", [])
                
                # Cache the result
                self._cache[icon_type] = icons
                return icons
        except Exception as e:
            print(f"Error fetching icons for {icon_type}: {e}")
            # Return fallback icons if AWS service is unavailable
            fallback_icons = self._get_fallback_icons(icon_type)
            # Cache the fallback too
            self._cache[icon_type] = fallback_icons
            return fallback_icons
    
    def _get_fallback_icons(self, icon_type: str) -> List[Dict[str, str]]:
        """
        Fallback icons if AWS service is unavailable
        """
        fallback_icons = {
            "categories": [
                {"name": "Beef", "icon": "🥩"},
                {"name": "Chicken", "icon": "🍗"},
                {"name": "Dessert", "icon": "🍰"},
                {"name": "Pasta", "icon": "🍝"},
                {"name": "Pork", "icon": "🥓"},
                {"name": "Seafood", "icon": "🦐"},
                {"name": "Vegetarian", "icon": "🥗"},
                {"name": "Vegan", "icon": "🌿"},
                {"name": "Breakfast", "icon": "🍳"},
                {"name": "Miscellaneous", "icon": "🍽️"},
            ],
            "areas": [
                {"name": "Chinese", "icon": "🥡"},
                {"name": "American", "icon": "🍔"},
                {"name": "British", "icon": "🇬🇧"},
                {"name": "Canadian", "icon": "🍁"},
                {"name": "Italian", "icon": "🍕"},
                {"name": "Mexican", "icon": "🌮"},
                {"name": "Thai", "icon": "🍜"},
                {"name": "Japanese", "icon": "🍱"},
                {"name": "French", "icon": "🥖"},
                {"name": "Indian", "icon": "🍛"},
            ]
        }
        return fallback_icons.get(icon_type, [])
    
    async def update_icon(self, icon_type: str, name: str, icon: str) -> bool:
        """
        Update a single icon
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{self.api_base_url}/icons", json={
                    "action": "update",
                    "type": icon_type,
                    "name": name,
                    "icon": icon
                })
                response.raise_for_status()
                return True
        except Exception as e:
            print(f"Error updating icon {name}: {e}")
            return False

# Global icon service instance
icon_service = IconService()
