from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Turn:
    role: str
    content: str


@dataclass
class ConversationMemory:
    """Short-term conversational memory for multi-turn follow-ups."""

    max_turns: int = 8
    turns: list[Turn] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        self.turns.append(Turn(role=role, content=content))
        if len(self.turns) > self.max_turns:
            self.turns = self.turns[-self.max_turns :]

    def as_context(self) -> str:
        if not self.turns:
            return ""
        lines = [f"{t.role}: {t.content}" for t in self.turns]
        return "\n".join(lines)

    def rewrite_followup(self, query: str) -> str:
        if not self.turns:
            return query
        last_user = next((t.content for t in reversed(self.turns) if t.role == "user"), "")
        if query.lower().startswith(("what about", "and ", "also ", "how about", "for that")):
            # Preserve a sufficiently specific follow-up as the retrieval query;
            # replaying the full previous question can bias retrieval toward it.
            if len(query.split()) >= 5:
                return query
            previous = last_user.lower()
            if any(term in query.lower() for term in ("color", "colour")) and any(
                term in previous for term in ("put", "wall", "light")
            ):
                return f"{query} light-directed put green red target cubby blocked lane"
            topic_hints = [
                (("put", "wall", "cubby", "dwell"), "put wall operations"),
                (("wave", "reservation"), "wave planning"),
                (("asn", "receiving", "carton"), "ASN receiving"),
                (("inventory", "sku", "variance"), "inventory"),
                (("pick", "picker", "congestion"), "pick path"),
            ]
            for keywords, hint in topic_hints:
                if any(keyword in previous for keyword in keywords):
                    return f"{query} {hint}"
            return f"{last_user} {query}"
        return query
