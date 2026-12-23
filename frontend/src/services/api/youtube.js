import { apiClient, unwrap } from './client';

const API_BASE = '/youtube';

export async function checkYouTubeAuthStatus() {
  const response = await apiClient.get(`${API_BASE}/auth/status`);
  return unwrap(response);
}

export async function getYouTubeAuthUrl() {
  const response = await apiClient.get(`${API_BASE}/auth/url`);
  return unwrap(response);
}

export async function disconnectYouTube() {
  await apiClient.post(`${API_BASE}/auth/disconnect`);
}

export async function listChannelVideos(maxResults = 50, pageToken = null) {
  const response = await apiClient.get(`${API_BASE}/videos`, {
    params: {
      max_results: maxResults,
      page_token: pageToken || undefined,
    },
  });
  return unwrap(response);
}

export async function listPlaylists(maxResults = 50, pageToken = null) {
  const response = await apiClient.get(`${API_BASE}/playlists`, {
    params: {
      max_results: maxResults,
      page_token: pageToken || undefined,
    },
  });
  return unwrap(response);
}

export async function listPlaylistItems(playlistId, maxResults = 50, pageToken = null) {
  const response = await apiClient.get(`${API_BASE}/playlists/${playlistId}/items`, {
    params: {
      max_results: maxResults,
      page_token: pageToken || undefined,
    },
  });
  return unwrap(response);
}

export async function publishToYouTube(formData) {
  const response = await apiClient.post(`${API_BASE}/publish`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return unwrap(response);
}
