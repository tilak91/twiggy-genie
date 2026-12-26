
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Maximum 20 allergen items"
    )
    city: str = Field(
        min_length=2,
        max_length=100,
        description="City must be between 2-100 characters"
    )
    budget: float = Field(
        gt=0,
        le=100000,
        description="Budget must be positive and reasonable (≤100000)"
    )

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, v):
        """Validate each allergen string."""
        for allergen in v:
            if not isinstance(allergen, str):
                raise ValueError("Each allergen must be a string")
            if not allergen.strip():
                raise ValueError("Allergen cannot be empty")
            if len(allergen) > 100:
                raise ValueError("Each allergen must be max 100 characters")
        return v

    @field_validator("city")
    @classmethod
    def validate_city(cls, v):
        """Validate city name."""
        if not v or not v.strip():
            raise ValueError("City cannot be empty")
        # Allow only alphanumeric, spaces, hyphens, apostrophes
        import re
        if not re.match(r"^[a-zA-Z0-9\s\-']+$", v):
            raise ValueError("City contains invalid characters")
        return v.strip()

