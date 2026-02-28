import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { uploadService } from '@/services/upload-service';
import type { SignedUrlRequest, BatchSignedUrlEntry, UploadJobDetail } from '@/services/upload-service';

// ── Concurrency helpers ──────────────────────────────────────

/** Run async tasks with bounded concurrency. */
async function mapWithConcurrency<T, R>(
  items: T[],
  concurrency: number,
  fn: (item: T) => Promise<R>,
): Promise<PromiseSettledResult<R>[]> {
  const results: PromiseSettledResult<R>[] = new Array(items.length);
  let nextIdx = 0;

  async function worker() {
    while (nextIdx < items.length) {
      const idx = nextIdx++;
      try {
        const value = await fn(items[idx]!);
        results[idx] = { status: 'fulfilled', value };
      } catch (reason: any) {
        results[idx] = { status: 'rejected', reason };
      }
    }
  }

  const workers = Array.from({ length: Math.min(concurrency, items.length) }, () => worker());
  await Promise.all(workers);
  return results;
}

/** Split an array into chunks of at most `size` items. */
function chunk<T>(arr: T[], size: number): T[][] {
  const chunks: T[][] = [];
  for (let i = 0; i < arr.length; i += size) {
    chunks.push(arr.slice(i, i + size));
  }
  return chunks;
}

// ── Upload result type ───────────────────────────────────────

export interface UploadFilesResult {
  jobId: number;
  status: string;
  totalFiles: number;
  uploadedCount: number;
  failedCount: number;
  failedFiles: string[];
  errorMessage?: string;
}

// ── Constants ────────────────────────────────────────────────

/** Backend limit for batch signed URL requests. */
const BATCH_SIGNED_URL_LIMIT = 50;

/** Max concurrent GCS PUT uploads to avoid overwhelming the browser. */
const MAX_CONCURRENT_UPLOADS = 10;

// ── Hooks ────────────────────────────────────────────────────

export function useUploadFile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      deviceType,
      file,
      sourceId,
    }: {
      deviceType: SignedUrlRequest['deviceType'];
      file: File;
      sourceId: number;
    }) => {
      const { uploadUrl } = await uploadService.getSignedUrl({
        deviceType,
        fileName: file.name,
      });
      await uploadService.uploadToGcs(uploadUrl, file);
      const result = await uploadService.triggerIngestion(sourceId);
      return result;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['upload-history'] });
    },
  });
}

export function useUploadFiles() {
  const queryClient = useQueryClient();

  return useMutation<
    UploadFilesResult,
    Error,
    {
      deviceType: SignedUrlRequest['deviceType'];
      files: File[];
      sourceId: number;
      onFileProgress?: (fileName: string, status: 'uploading' | 'done' | 'error') => void;
    }
  >({
    mutationFn: async ({ deviceType, files, sourceId, onFileProgress }) => {
      // Build O(1) lookup for file objects by name
      const fileMap = new Map(files.map((f) => [f.name, f]));

      // Step 1: Request signed URLs — batches of 50, fetched in parallel
      const fileEntries = files.map((f) => ({ deviceType, fileName: f.name }));
      const batches = chunk(fileEntries, BATCH_SIGNED_URL_LIMIT);

      const batchResults = await Promise.allSettled(
        batches.map((batch) => uploadService.getBatchSignedUrls({ files: batch })),
      );

      const allUrls: BatchSignedUrlEntry[] = [];
      const signUrlErrors: string[] = [];

      batchResults.forEach((result, idx) => {
        if (result.status === 'fulfilled') {
          allUrls.push(...result.value.urls);
        } else {
          // Mark files in this failed batch as errors
          for (const entry of batches[idx]!) {
            onFileProgress?.(entry.fileName, 'error');
          }
          const err = result.reason;
          signUrlErrors.push(err?.detail || err?.message || 'Failed to get upload URLs');
        }
      });

      if (allUrls.length === 0) {
        throw new Error(
          `Failed to get signed URLs for all ${files.length} files: ${signUrlErrors.join('; ')}`,
        );
      }

      // Step 2: Upload files to GCS with bounded concurrency (10 at a time)
      let successCount = 0;
      const failedFiles: string[] = [];

      await mapWithConcurrency(allUrls, MAX_CONCURRENT_UPLOADS, async (entry) => {
        const file = fileMap.get(entry.fileName);
        if (!file) return;
        onFileProgress?.(entry.fileName, 'uploading');
        try {
          await uploadService.uploadToGcs(entry.uploadUrl, file);
          onFileProgress?.(entry.fileName, 'done');
          successCount++;
        } catch {
          onFileProgress?.(entry.fileName, 'error');
          failedFiles.push(entry.fileName);
        }
      });

      if (successCount === 0) {
        throw new Error(
          `All ${files.length} file uploads failed. Check your network connection and try again.`,
        );
      }

      // Step 3: Trigger ingestion for successfully uploaded files
      const result = await uploadService.triggerIngestion(sourceId);

      return {
        jobId: result.jobId,
        status: result.status,
        totalFiles: files.length,
        uploadedCount: successCount,
        failedCount: failedFiles.length + (files.length - allUrls.length), // include sign-url failures
        failedFiles,
      };
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['upload-history'] });
    },
  });
}

export function useUploadHistory(page = 1, limit = 20) {
  return useQuery({
    queryKey: ['upload-history', page, limit],
    queryFn: () => uploadService.getUploadHistory(page, limit),
    staleTime: 30 * 1000,
  });
}

export function useActiveSources() {
  return useQuery({
    queryKey: ['active-sources'],
    queryFn: () => uploadService.getActiveSources(),
    staleTime: 5 * 60 * 1000,
  });
}

export function useJobStatus(jobId: number | null) {
  return useQuery<UploadJobDetail>({
    queryKey: ['job-status', jobId],
    queryFn: () => uploadService.getJobStatus(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data?.status === 'completed' || data?.status === 'failed') return false;
      return 3000;
    },
  });
}
