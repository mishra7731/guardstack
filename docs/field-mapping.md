# Field mapping: source JSON → JobPosting

| JobPosting       | Greenhouse                                  | Lever                                             |
|------------------|---------------------------------------------|---------------------------------------------------|
| external_id      | id → str                                    | id                                                |
| title            | title                                       | text                                              |
| location         | location.name (offices ignored for now)     | categories.location                               |
| department       | departments[0].name or None                 | categories.team                                   |   
| url              | absolute_url                                | hostedUrl                                         |
| posted_at        | first_published                             | createdAt (ms → datetime, UTC)                    |   
| remote           | "remote" in location → True, else None      | workplaceType: remote→True, onsite/hybrid→False, else None|
| description_html | content, after html.unescape                | description (JSON-escaped only; no unescape)      |
| description_text | content → unescape → BeautifulSoup          | descriptionPlain + lists + additionalPlain        |




## Known limitations
- Greenhouse: only the primary location is kept; `offices` may list more.
- Greenhouse: salary lives inside `content` HTML; not extracted yet.
- Both: descriptions include company boilerplate (EEO, privacy text).

## Response shape
- Greenhouse: object, jobs under "jobs"; ids are numbers
- Lever: plain list of jobs; ids are UUID strings