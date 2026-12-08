# Phase 7: Loan Application Feature

**Duration:** 4-5 hours

## Flow
1. User enters loan need + amount
2. Frontend calls POST `/api/loans/recommend`
3. Display AI-generated suggestions
4. User selects and submits application

## Components
- `LoanApplicationForm.tsx`
- `LoanSuggestionCard.tsx`
- `RecommendationsList.tsx`

## State Management
```tsx
const [recommendations, setRecommendations] = useState([]);
const [loading, setLoading] = useState(false);

const getSuggestions = async () => {
  setLoading(true);
  const result = await apiClient.post('/api/loans/recommend', formData);
  setRecommendations(result.data.recommendations);
  setLoading(false);
};
```
