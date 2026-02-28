export type AlbumTheme = "pegboard" | "feltboard" | "bookshelf";
export type FrameStyle = "none" | "kodak_film" | "polaroid" | "oil_paint";
export type FilterPreset = "kodak_2383" | "polaroid_fade" | "oil_canvas";
export type ProcessStatus = "queued" | "processing" | "done" | "failed";
export type MediumType = "polaroid" | "film";
export type DevelopStage = "queued" | "instant_develop" | "darkroom_pending" | "darkroom_done" | "failed";
export type DevelopPipeline = "polaroid_reveal" | "film_negative_scan";
export type HomeState = "processing" | "ready_in_dock" | "placed_success" | "recycled";
export type RollType = "135_24" | "135_36" | "120_645" | "120_66" | "120_67" | "120_69";
export type BatchActiveStage = "queued" | "developing" | "scanning" | "framing" | "done" | "failed";

export interface StyleLock {
  preset: FilterPreset;
  params: Record<string, number | string>;
  lockedAt: string;
  source: "ai_suggested" | "user_selected";
}

export interface Album {
  id: string;
  name: string;
  theme: AlbumTheme;
  ceremonyFlow: "darkroom_develop";
  styleLock: StyleLock;
  coverImageId?: string | null;
  imageCount?: number;
  isHomeBoard?: boolean;
  createdAt: string;
}

export interface Layout {
  imageId: string;
  x: number;
  y: number;
  w: number;
  h: number;
  rotation: number;
  z: number;
}

export interface ImageAsset {
  id: string;
  albumId: string;
  originalUrlLocal: string;
  originalUrlObject: string;
  renderedUrlLocal: string;
  renderedUrlObject: string;
  negativeUrlLocal: string;
  negativeUrlObject: string;
  frameStyle: FrameStyle;
  filterPreset: FilterPreset;
  medium: MediumType;
  developStage: DevelopStage;
  developPipeline: DevelopPipeline;
  filmPreset?: string | null;
  homeState: HomeState;
  boardId?: string | null;
  frameAppliedAt?: string | null;
  processBatchId?: string | null;
  rollType?: RollType | null;
  rollFrameIndex?: number | null;
  placedAt?: string | null;
  recycledAt?: string | null;
  aiTags: string[];
  aiCategory: string;
  score: number;
  processStatus: ProcessStatus;
  degraded: boolean;
  fallbackUsed: boolean;
  isFavorite: boolean;
  deletedAt?: string | null;
  capturedAt?: string | null;
  layout: Layout;
  createdAt: string;
}

export interface RecommendationItem {
  imageId: string;
  score: number;
  reason: string;
}

export interface Preferences {
  defaultMedium: MediumType;
  lastFilmPreset?: string | null;
}

export interface FilmPreset {
  id: string;
  filterPreset: FilterPreset;
  params: Record<string, number | string>;
}

export interface HomeBoardDetail {
  board: Album;
  items: ImageAsset[];
  total: number;
}

export interface ProcessBatch {
  id: string;
  mediumType: MediumType;
  rollType?: RollType | null;
  totalFrames: number;
  doneFrames: number;
  failedFrames: number;
  status: "queued" | "processing" | "done" | "failed";
  activeStage: BatchActiveStage;
  progress: number;
  createdAt: string;
}

const apiBase = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${apiBase}${path}`, {
    ...init,
    headers: {
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }

  return (await res.json()) as T;
}

export function toMediaUrl(url: string): string {
  if (!url) {
    return "";
  }
  if (url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }
  if (url.startsWith("/media/")) {
    return `${apiBase}${url}`;
  }
  return url;
}

export async function listAlbums(): Promise<Album[]> {
  return request<Album[]>("/v1/albums");
}

export async function createAlbum(name: string, theme: AlbumTheme): Promise<Album> {
  return request<Album>("/v1/albums", {
    method: "POST",
    body: JSON.stringify({ name, theme }),
    headers: { "Content-Type": "application/json" },
  });
}

export async function homeBoards(): Promise<Album[]> {
  const payload = await request<{ boards: Album[] }>("/v1/home/boards");
  return payload.boards;
}

export async function homeBoardDetail(boardId: string): Promise<HomeBoardDetail> {
  return request<HomeBoardDetail>(`/v1/home/boards/${boardId}`);
}

export async function homeDock(boardId?: string): Promise<ImageAsset[]> {
  const qs = boardId ? `?boardId=${boardId}` : "";
  const payload = await request<{ boardId?: string; items: ImageAsset[]; total: number }>(
    `/v1/home/dock${qs}`,
  );
  return payload.items;
}

export async function pasteToBoard(
  boardId: string,
  payload: { imageId: string; x: number; y: number; rotation?: number },
): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/home/boards/${boardId}/paste`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updatePlacement(
  boardId: string,
  imageId: string,
  payload: { x: number; y: number; rotation?: number },
): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/home/boards/${boardId}/placements/${imageId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function removeFromBoard(boardId: string, imageId: string): Promise<void> {
  await request(`/v1/home/boards/${boardId}/remove`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageId }),
  });
}

export async function updateAlbum(albumId: string, payload: { name?: string; theme?: AlbumTheme }): Promise<Album> {
  return request<Album>(`/v1/albums/${albumId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
    headers: { "Content-Type": "application/json" },
  });
}

export async function getAlbum(albumId: string): Promise<Album> {
  return request<Album>(`/v1/albums/${albumId}`);
}

export async function listImages(albumId: string, tab: "all" | "favorites" = "all"): Promise<ImageAsset[]> {
  const payload = await request<{ albumId: string; items: ImageAsset[]; total: number }>(
    `/v1/albums/${albumId}/images?size=200&tab=${tab}`,
  );
  return payload.items;
}

export async function listAllImages(params?: {
  albumId?: string;
  tab?: "all" | "favorites" | "deleted";
  page?: number;
  size?: number;
}): Promise<{ items: ImageAsset[]; total: number; page: number; size: number }> {
  const query = new URLSearchParams();
  if (params?.albumId) {
    query.set("albumId", params.albumId);
  }
  if (params?.tab) {
    query.set("tab", params.tab);
  }
  if (params?.page) {
    query.set("page", String(params.page));
  }
  if (params?.size) {
    query.set("size", String(params.size));
  }

  const qs = query.toString();
  return request<{ items: ImageAsset[]; total: number; page: number; size: number }>(`/v1/images${qs ? `?${qs}` : ""}`);
}

export async function randomizeLayout(albumId: string): Promise<void> {
  await request(`/v1/albums/${albumId}/layout:randomize`, { method: "POST" });
}

export async function uploadImages(albumId: string, files: File[], medium?: MediumType): Promise<ImageAsset[]> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  if (medium) {
    form.append("medium", medium);
  }

  const payload = await request<{ albumId: string; items: ImageAsset[] }>(
    `/v1/albums/${albumId}/images:upload`,
    { method: "POST", body: form },
  );
  return payload.items;
}

export async function studioUpload(files: File[], boardId?: string): Promise<{ boardId: string; items: ImageAsset[] }> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  if (boardId) {
    form.append("boardId", boardId);
  }
  return request<{ boardId: string; items: ImageAsset[] }>("/v1/studio/uploads", {
    method: "POST",
    body: form,
  });
}

export async function studioLibrary(state?: HomeState): Promise<ImageAsset[]> {
  const qs = state ? `?state=${state}` : "";
  const payload = await request<{ state?: HomeState; items: ImageAsset[]; total: number }>(
    `/v1/studio/library${qs}`,
  );
  return payload.items;
}

export async function studioProcessBatch(payload: {
  imageIds: string[];
  mediumType: MediumType;
  rollType?: RollType;
  animationProfile?: "cinematic_fast";
  defaultParams?: Record<string, number | string>;
}): Promise<ProcessBatch> {
  return request<ProcessBatch>("/v1/studio/process-batches", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function studioBatch(batchId: string): Promise<ProcessBatch> {
  return request<ProcessBatch>(`/v1/studio/process-batches/${batchId}`);
}

export async function studioSetFrame(imageId: string, frameStyle: FrameStyle): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/studio/images/${imageId}/frame`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ frameStyle }),
  });
}

export async function studioBatchFrame(
  imageIds: string[],
  frameStyle: FrameStyle,
): Promise<{ affected: number; details: string; ids: string[] }> {
  return request<{ affected: number; details: string; ids: string[] }>("/v1/studio/images:batch-frame", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageIds, frameStyle }),
  });
}

export async function studioReprocess(imageId: string, params: Record<string, number | string>): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/studio/images/${imageId}/reprocess`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ params }),
  });
}

export async function studioRecycle(): Promise<ImageAsset[]> {
  const payload = await request<{ state: HomeState; items: ImageAsset[]; total: number }>("/v1/studio/recycle");
  return payload.items;
}

export async function restoreRecycleToDock(imageId: string): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/studio/recycle/${imageId}/restore-to-dock`, {
    method: "POST",
  });
}

export async function deleteRecycleImage(imageId: string): Promise<void> {
  await request(`/v1/studio/recycle/${imageId}`, { method: "DELETE" });
}

export async function setImageFrame(imageId: string, frameStyle: FrameStyle): Promise<ImageAsset> {
  return request<ImageAsset>(`/v1/images/${imageId}/frame`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ frameStyle }),
  });
}

export async function relockStyle(albumId: string): Promise<Album> {
  return request<Album>(`/v1/albums/${albumId}/style:relock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sampleImageIds: [] }),
  });
}

export async function recommendations(albumId: string): Promise<RecommendationItem[]> {
  const payload = await request<{
    albumId: string;
    anchorImageId: string | null;
    recommendations: RecommendationItem[];
  }>(`/v1/albums/${albumId}/recommendations`);
  return payload.recommendations;
}

export async function batchMoveImages(imageIds: string[], toAlbumId: string): Promise<void> {
  await request(`/v1/images:batch-move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageIds, toAlbumId }),
  });
}

export async function batchFavoriteImages(imageIds: string[], favorite: boolean): Promise<void> {
  await request(`/v1/images:batch-favorite`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageIds, favorite }),
  });
}

export async function batchDeleteImages(imageIds: string[], softDelete = true): Promise<void> {
  await request(`/v1/images:batch`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageIds, softDelete }),
  });
}

export async function restoreImages(imageIds: string[]): Promise<void> {
  await request(`/v1/images:restore`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ imageIds }),
  });
}

export async function getDarkroomQueue(albumId?: string): Promise<ImageAsset[]> {
  const qs = albumId ? `?albumId=${albumId}` : "";
  const payload = await request<{ items: ImageAsset[]; total: number }>(`/v1/darkroom/queue${qs}`);
  return payload.items;
}

export async function applyDarkroom(payload: {
  imageIds: string[];
  filmPreset: string;
  intensity: number;
}): Promise<void> {
  await request(`/v1/darkroom/apply`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function getPreferences(): Promise<Preferences> {
  return request<Preferences>("/v1/preferences/medium");
}

export async function setDefaultMedium(defaultMedium: MediumType): Promise<Preferences> {
  return request<Preferences>("/v1/preferences/medium", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ defaultMedium }),
  });
}

export const API_BASE = apiBase;
