# Phase 6: Profile Creation Feature

**Duration:** 2-3 hours

## End-to-End Flow
1. User fills ProfileForm
2. Uploads photo
3. Submits → POST `/api/profiles/create`
4. Redirects to Dashboard

## Components
- `ProfileForm.tsx` - Form with validation
- `PhotoUpload.tsx` - Image upload component
- `ProfilePreview.tsx` - Review before submit

## API Integration
```ts
const createProfile = async (data) => {
  const response = await apiClient.post('/api/profiles/create', data);
  return response.data;
};
```
