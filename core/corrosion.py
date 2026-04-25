"""
Corrosion resistance database: ratings for 13 alloys × 12 environments.
Ratings: A=Excellent, B=Good, C=Fair, D=Poor, X=Not recommended.
"""
from __future__ import annotations
from dataclasses import dataclass

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)

# (alloy_key → {environment → rating})
_DB: dict[str, dict[str, str]] = {
    "S31603": {  # 316L
        "seawater": "B", "sulfuric_acid": "B", "hydrochloric_acid": "D",
        "nitric_acid": "A", "phosphoric_acid": "B", "caustic_soda": "A",
        "chlorides": "B", "h2s_wet": "C", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "S30400": {  # 304
        "seawater": "C", "sulfuric_acid": "C", "hydrochloric_acid": "D",
        "nitric_acid": "A", "phosphoric_acid": "B", "caustic_soda": "A",
        "chlorides": "C", "h2s_wet": "D", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "S32205": {  # 2205 Duplex
        "seawater": "A", "sulfuric_acid": "B", "hydrochloric_acid": "C",
        "nitric_acid": "A", "phosphoric_acid": "A", "caustic_soda": "B",
        "chlorides": "A", "h2s_wet": "B", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "S32750": {  # SAF 2507
        "seawater": "A", "sulfuric_acid": "A", "hydrochloric_acid": "B",
        "nitric_acid": "A", "phosphoric_acid": "A", "caustic_soda": "B",
        "chlorides": "A", "h2s_wet": "A", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "N06625": {  # IN-625
        "seawater": "A", "sulfuric_acid": "A", "hydrochloric_acid": "A",
        "nitric_acid": "A", "phosphoric_acid": "A", "caustic_soda": "A",
        "chlorides": "A", "h2s_wet": "A", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "N10276": {  # Hastelloy C-276
        "seawater": "A", "sulfuric_acid": "A", "hydrochloric_acid": "A",
        "nitric_acid": "B", "phosphoric_acid": "A", "caustic_soda": "A",
        "chlorides": "A", "h2s_wet": "A", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "K02600": {  # A36 carbon steel
        "seawater": "D", "sulfuric_acid": "X", "hydrochloric_acid": "X",
        "nitric_acid": "X", "phosphoric_acid": "D", "caustic_soda": "C",
        "chlorides": "D", "h2s_wet": "D", "crude_oil": "C",
        "steam": "C", "freshwater": "C", "atmospheric": "C",
    },
    "K02501": {  # A516-70
        "seawater": "D", "sulfuric_acid": "X", "hydrochloric_acid": "X",
        "nitric_acid": "X", "phosphoric_acid": "D", "caustic_soda": "C",
        "chlorides": "D", "h2s_wet": "D", "crude_oil": "C",
        "steam": "C", "freshwater": "C", "atmospheric": "C",
    },
    "R56400": {  # Ti-6Al-4V
        "seawater": "A", "sulfuric_acid": "C", "hydrochloric_acid": "D",
        "nitric_acid": "A", "phosphoric_acid": "B", "caustic_soda": "C",
        "chlorides": "A", "h2s_wet": "B", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "A96061": {  # AA6061
        "seawater": "B", "sulfuric_acid": "D", "hydrochloric_acid": "X",
        "nitric_acid": "C", "phosphoric_acid": "D", "caustic_soda": "X",
        "chlorides": "C", "h2s_wet": "C", "crude_oil": "A",
        "steam": "C", "freshwater": "A", "atmospheric": "A",
    },
    "N06022": {  # Hastelloy C-22
        "seawater": "A", "sulfuric_acid": "A", "hydrochloric_acid": "A",
        "nitric_acid": "A", "phosphoric_acid": "A", "caustic_soda": "A",
        "chlorides": "A", "h2s_wet": "A", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "S31254": {  # 254 SMO
        "seawater": "A", "sulfuric_acid": "A", "hydrochloric_acid": "B",
        "nitric_acid": "A", "phosphoric_acid": "A", "caustic_soda": "B",
        "chlorides": "A", "h2s_wet": "B", "crude_oil": "A",
        "steam": "A", "freshwater": "A", "atmospheric": "A",
    },
    "G41400": {  # 4140 steel
        "seawater": "D", "sulfuric_acid": "X", "hydrochloric_acid": "X",
        "nitric_acid": "X", "phosphoric_acid": "D", "caustic_soda": "C",
        "chlorides": "D", "h2s_wet": "D", "crude_oil": "C",
        "steam": "C", "freshwater": "C", "atmospheric": "C",
    },
}

RATING_DESCRIPTIONS = {
    "A": "Excellent — generally resistant, <0.1 mm/yr",
    "B": "Good — slightly attacked, 0.1–0.5 mm/yr",
    "C": "Fair — moderately attacked, 0.5–1.3 mm/yr",
    "D": "Poor — attacked, >1.3 mm/yr",
    "X": "Not recommended",
}


@dataclass
class CorrosionRating:
    alloy_uns: str
    environment: str
    rating: str
    description: str


class CorrosionDatabase:
    """Query corrosion resistance ratings."""

    ENVIRONMENTS = list(next(iter(_DB.values())).keys())
    ALLOYS = list(_DB.keys())

    def get_rating(self, uns: str, environment: str) -> CorrosionRating:
        alloy = uns.upper()
        env = environment.lower().replace(" ", "_").replace("-", "_")
        if alloy not in _DB:
            raise MaterialNotFoundError(alloy)
        if env not in _DB[alloy]:
            raise InvalidInputError(
                f"Unknown environment '{environment}'. "
                f"Valid: {self.ENVIRONMENTS}"
            )
        rating = _DB[alloy][env]
        return CorrosionRating(
            alloy_uns=alloy,
            environment=env,
            rating=rating,
            description=RATING_DESCRIPTIONS[rating],
        )

    def get_all_ratings(self, uns: str) -> dict[str, CorrosionRating]:
        alloy = uns.upper()
        if alloy not in _DB:
            raise MaterialNotFoundError(alloy)
        return {
            env: self.get_rating(alloy, env)
            for env in self.ENVIRONMENTS
        }

    def compare(self, uns_list: list[str], environment: str) -> list[CorrosionRating]:
        results = []
        for uns in uns_list:
            try:
                results.append(self.get_rating(uns, environment))
            except (MaterialNotFoundError, InvalidInputError):
                pass
        return sorted(results, key=lambda r: r.rating)
