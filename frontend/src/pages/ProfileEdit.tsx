import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import PhotoUpload from '../components/PhotoUpload';
import ProfileForm from '../components/ProfileForm';
import { profileApi, uploadApi, getErrorMessage, photoUrl, type Profile } from '../services/api';
import { formValuesToProfileInput, profileToFormValues, type ProfileFormValues } from '../utils/profileForm';

export default function ProfileEdit() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [missing, setMissing] = useState(false);
  const [photo, setPhoto] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    profileApi
      .me()
      .then(setProfile)
      .catch((err) => {
        if (axios.isAxiosError(err) && err.response?.status === 404) setMissing(true);
        else setError(getErrorMessage(err));
      })
      .finally(() => setLoading(false));
  }, []);

  const save = async (values: ProfileFormValues) => {
    if (!profile) return;
    setError(null);

    try {
      await profileApi.update(profile.profile_id, formValuesToProfileInput(values));
    } catch (err) {
      setError(getErrorMessage(err));
      return;
    }

    // Details are saved at this point. Upload only if a new photo was picked.
    let warning: string | undefined;
    if (photo) {
      try {
        await uploadApi.photo(photo);
      } catch (err) {
        warning = `Your changes were saved, but the photo could not be uploaded: ${getErrorMessage(err)}.`;
      }
    }
    navigate('/dashboard', { state: warning ? { warning } : undefined });
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-xl">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Edit Profile</h1>

      {loading && <p className="text-gray-500">Loading…</p>}
      {error && <p className="text-red-600 text-sm mb-3">{error}</p>}

      {missing && (
        <p className="text-gray-600">
          You don't have a profile yet.{' '}
          <Link to="/profile/create" className="text-indigo-600 hover:underline">
            Create one →
          </Link>
        </p>
      )}

      {profile && (
        <ProfileForm defaultValues={profileToFormValues(profile)} submitLabel="Save changes" onSubmit={save}>
          <PhotoUpload value={photo} onChange={setPhoto} existingUrl={photoUrl(profile.profile_photo_url)} />
        </ProfileForm>
      )}
    </div>
  );
}
