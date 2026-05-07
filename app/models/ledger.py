from dataclasses import dataclass
from typing import Optional


@dataclass
class Ledger:
    id: Optional[int] = None
    name: str = ''
    currency: str = 'CNY'
    description: str = ''
    created_at: str = ''
    updated_at: str = ''
