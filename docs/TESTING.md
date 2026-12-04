# Testing and Validation

## Verified Results

| Test | Result |
|---|---|
| Database integrity check | Passed |
| Foreign key violations | Zero at validation |
| Database functional query tests | 8 passed |
| Authentication backend tests | 9 passed |
| Browser authentication checklist | 10 passed |
| Unauthorized chat request | HTTP 401 |
| Removed user endpoint | HTTP 404 |
| React production build | Passed |
| Docker backend build | Passed |
| Docker frontend build | Passed |
| Custom favicon availability | HTTP 200 |

## Demonstrated AI Test

Query: Suggest a high protein vegetarian recipe

Minimum reported protein: 20 g

Returned recipes:

1. Baked Stuffed Butternut Squash, Vegetarian
   Reported protein: 34.9 g

2. Veggie Tofu Stir-Fry With Sesame Seeds
   Over Brown Rice
   Reported protein: 30.5 g

3. Easy Chilli Beans
   Reported protein: 20.6 g

The response included retrieved sources,
similarity scores and allergen warnings.

## Other Functional Tests

- Apple nutrition lookup
- Vegetarian biryani search
- Vegan tofu search
- Combined dietary and protein filters
- Recipe details and ingredient display
- Preference persistence after login
- Session restoration and logout

## Known Limitations

- Allergen detection is keyword-based.
- Sesame is not included in the eight allergens.
- Cross-contamination cannot be detected.
- Recipe nutrition serving basis is unverified.
- AI responses may contain factual errors.
- Dietary classification is heuristic.
- Not all dietary preferences have strict filters.
- No formal retrieval accuracy benchmark.
- No formal LLM accuracy benchmark.
- No independent security audit.
- No email verification or password recovery.
- No login rate limiting.
- No server-side token revocation.
- Browser session storage holds JWT tokens.
- Chat history is not persistently stored.
- Gemini requires internet and API availability.
- Dietary and nutrition targets are submitted
  by the frontend for individual chat requests.

Similarity scores are not accuracy percentages.

The prototype is not a medical advisory system.
