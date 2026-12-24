import { Key, ShieldCheck } from 'lucide-react';

import { useEffect, useState } from 'react';

import { Card, CardBody, CardHeader } from '../ui/Card';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import {
  clearAppPassword,
  clearAuthRequired,
  getStoredAppPassword,
  isAuthRequired,
  setAppPassword,
} from '../../services/api/client';

/**
 * Local-first setup password panel.
 *
 * When the backend has APP_PASSWORD configured, every state-changing request
 * must send ``Authorization: Bearer <password>``. The password is stored in
 * localStorage and attached automatically by the API client. This panel lets
 * the user enter it once; it persists across refreshes.
 *
 * If a 401 response was received (wrong/missing password), a banner tells the
 * user to set the password here.
 */
export function AuthPanel() {
  const [password, setPassword] = useState(getStoredAppPassword() || '');
  const [confirm, setConfirm] = useState('');
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  // Clear the "auth required" flag when the user visits Settings to fix it.
  useEffect(() => {
    clearAuthRequired();
  }, []);

  const hasStoredPassword = Boolean(password);
  const authRequired = isAuthRequired();

  const handleSave = async (e) => {
    e.preventDefault();
    setError(null);
    setSaved(false);
    clearAuthRequired();

    if (!password) {
      clearAppPassword();
      setSaved(true);
      return;
    }

    if (password !== confirm) {
      setError('Password and confirmation do not match.');
      return;
    }

    try {
      setAppPassword(password);
      setSaved(true);
    } catch (exc) {
      setError(`Failed to save password: ${exc}`);
    }
  };

  return (
    <Card>
      <CardHeader
        title="Setup password"
        description={
          authRequired
            ? 'A request was rejected (401). Set the backend APP_PASSWORD here.'
            : 'Local-first auth for state-changing endpoints.'
        }
      />
      <CardBody>
        {authRequired && (
          <Alert variant="warning" title="Authentication required">
            The backend requires a password for uploads, jobs, and other
            write actions. Enter it below and save.
          </Alert>
        )}
        {error && <Alert variant="error" title={error} />}
        {saved && (
          <Alert
            variant="success"
            title={hasStoredPassword ? 'Password saved.' : 'Password cleared (auth disabled).'}
          />
        )}
        <form onSubmit={handleSave} className="space-y-3">
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm font-medium">
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              Access password
            </label>
            <Input
              type="password"
              placeholder={authRequired ? 'Required: enter backend APP_PASSWORD' : 'Enter backend APP_PASSWORD'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <p className="text-xs text-muted">
              Matches APP_PASSWORD in the backend .env. Leave empty to disable auth.
            </p>
          </div>
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm font-medium">
              <Key className="h-4 w-4" aria-hidden="true" />
              Confirm password
            </label>
            <Input
              type="password"
              placeholder="Confirm password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
          </div>
          <div className="flex justify-end">
            <Button type="submit" disabled={!password && !confirm && !saved}>
              {hasStoredPassword ? 'Update password' : password ? 'Save password' : 'Disable auth'}
            </Button>
          </div>
        </form>
      </CardBody>
    </Card>
  );
}

export default AuthPanel;
