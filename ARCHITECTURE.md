# Architecture
React chat -> Genie agent (:5000) -> MCP server (:8001) -> Commerce API (:8000) -> SQLite.

- The confirmation id is checked in code (owner, expiry, single use, unchanged cart), so a prompt cannot skip it. The agent also requires a "yes" after a preview shown in an earlier turn.
- Diet and allergen checks run in the API. Restaurant descriptions are not returned to the model.
- The agent asks when a request is too vague to search, and otherwise acts (prompt rule).
- Other MCP clients are trusted to show the preview to their user before placing it.
