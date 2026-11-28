from dataclasses import dataclass

StateKey = tuple[tuple[str, int], ...] 

@dataclass(frozen = True, order = True)
class Action:
    method: str
    path:str
    
@dataclass(frozen = True)
class ActionResult:
    status_code: int