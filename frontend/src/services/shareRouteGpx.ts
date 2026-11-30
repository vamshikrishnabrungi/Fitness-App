import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { api } from '../utils/api';

export async function shareRouteGpx(routeId: string): Promise<void> {
  if (!await Sharing.isAvailableAsync()) {
    throw new Error('File sharing is unavailable on this device.');
  }

  const content = await api.getText(`/routes/${encodeURIComponent(routeId)}/export.gpx?redact_endpoints=true`);
  const file = new File(Paths.cache, `runlete-route-${routeId}-shared.gpx`);
  file.write(content);
  await Sharing.shareAsync(file.uri, { mimeType: 'application/gpx+xml', UTI: 'com.topografix.gpx' });
}
