interface StoredObject {
  body: string;
  uploaded: Date;
}

export class MemoryR2Bucket {
  private readonly objects = new Map<string, StoredObject>();

  constructor(seed: Record<string, string> = {}) {
    for (const [key, body] of Object.entries(seed)) {
      this.objects.set(key, { body, uploaded: new Date("2026-12-20T05:00:00Z") });
    }
  }

  async get(key: string): Promise<R2ObjectBody | null> {
    const stored = this.objects.get(key);
    if (!stored) {
      return null;
    }
    return this.toBody(key, stored);
  }

  async head(key: string): Promise<R2Object | null> {
    const stored = this.objects.get(key);
    if (!stored) {
      return null;
    }
    return this.toObject(key, stored);
  }

  async list(options: R2ListOptions = {}): Promise<R2Objects> {
    const prefix = options.prefix ?? "";
    const limit = options.limit ?? 1000;
    const keys = [...this.objects.keys()].filter((key) => key.startsWith(prefix)).sort();
    const start = options.cursor ? Number(options.cursor) : 0;
    const slice = keys.slice(start, start + limit);
    const objects = slice.map((key) => this.toObject(key, this.objects.get(key)!));
    const next = start + slice.length;
    return {
      objects,
      truncated: next < keys.length,
      cursor: next < keys.length ? String(next) : undefined,
      delimitedPrefixes: [],
    } as unknown as R2Objects;
  }

  private toObject(key: string, stored: StoredObject): R2Object {
    const size = new TextEncoder().encode(stored.body).byteLength;
    return {
      key,
      version: "test",
      size,
      etag: "etag",
      httpEtag: '"etag"',
      uploaded: stored.uploaded,
      httpMetadata: {},
      customMetadata: {},
      checksums: {},
      storageClass: "Standard",
      writeHttpMetadata() {},
    } as unknown as R2Object;
  }

  private toBody(key: string, stored: StoredObject): R2ObjectBody {
    const object = this.toObject(key, stored);
    return {
      ...object,
      body: new Response(stored.body).body,
      bodyUsed: false,
      async text() {
        return stored.body;
      },
      async json() {
        return JSON.parse(stored.body) as unknown;
      },
      async arrayBuffer() {
        return new TextEncoder().encode(stored.body).buffer;
      },
      async blob() {
        return new Blob([stored.body]);
      },
    } as unknown as R2ObjectBody;
  }
}

export async function sha256Hex(material: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(material));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}
