import { api } from '../utils/api';

export async function shareRouteGpx(routeId: string): Promise<void> {
  const content = await api.getText(`/routes/${encodeURIComponent(routeId)}/export.gpx?redact_endpoints=true`);
  const url = URL.createObjectURL(new Blob([content], { type: 'application/gpx+xml' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `runlete-route-${routeId}-shared.gpx`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1_000);
}
