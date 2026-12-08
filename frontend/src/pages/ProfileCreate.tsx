import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import PhotoUpload from '../components/PhotoUpload';
import ProfileForm from '../components/ProfileForm';
import ProfilePreview from '../components/ProfilePreview';
import { profileApi, uploadApi, getErrorMessage } from '../services/api';
import { formValuesToProfileInput, type ProfileFormValues } from '../utils/profileForm';

export default function ProfileCreate() {
  const navigate = useNavigate();
  const [checking, setChecking] = useState(true);
  const [step, setStep] = useState<'form' | 'preview'>('form');
  const [values, setValues] = useState<ProfileFormValues | undefined>();
  const [photo, setPhoto] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // A user can only have one profile; send existing users to the dashboard.
  useEffect(() => {
    let cancelled = false;
    profileApi
      .me()
      .then(() => {
        if (!cancelled) navigate('/dashboard', { replace: true });
      })
      .catch((err) => {
        // 404 = no profile yet, which is what we want here.
        if (cancelled) return;
        if (!(axios.isAxiosError(err) && err.response?.status === 404)) setError(getErrorMessage(err));
        setChecking(false);
      });
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  const confirm = async () => {
    if (!values || submitting) return;
    setSubmitting(true);
    setError(null);

    try {
      await profileApi.create(formValuesToProfileInput(values));
    } catch (err) {
      setError(getErrorMessage(err));
      setSubmitting(false);
      return;
    }

    // The profile exists now, so a failed photo upload must not block the user
    // (retrying create would fail). Continue and tell the dashboard.
    let warning: string | undefined;
    if (photo) {
      try {
        await uploadApi.photo(photo);
      } catch (err) {
        warning = `Your profile was saved, but the photo could not be uploaded: ${getErrorMessage(err)}.`;
      }
    }
    navigate('/dashboard', { state: warning ? { warning } : undefined });
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-xl">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">
        {step === 'form' ? 'Create Profile' : 'Review Profile'}
      </h1>

      {checking ? (
        <p className="text-gray-500">Loading…</p>
      ) : step === 'form' ? (
        <>
          {error && <p className="text-red-600 text-sm mb-3">{error}</p>}
          <ProfileForm
            defaultValues={values}
            submitLabel="Review"
            onSubmit={(v) => {
              setValues(v);
              setError(null);
              setStep('preview');
            }}
          >
            <PhotoUpload value={photo} onChange={setPhoto} />
          </ProfileForm>
        </>
      ) : (
        values && (
          <ProfilePreview
            values={values}
            photo={photo}
            submitting={submitting}
            error={error}
            onEdit={() => {
              setError(null);
              setStep('form');
            }}
            onConfirm={confirm}
          />
        )
      )}
    </div>
  );
}
