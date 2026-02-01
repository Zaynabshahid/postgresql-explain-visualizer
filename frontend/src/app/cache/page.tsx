"use client";

import { useEffect, useState } from "react";
import { Zap, Trash2, RefreshCw, Key, Clock, BarChart3 } from "lucide-react";
import { cacheApi } from "@/lib/api";

interface CacheStats {
  total_entries: number;
  max_size: number;
  utilization: number;
  hits: number;
  misses: number;
  hit_rate: number;
  evictions: number;
  default_ttl: number;
}

export default function CachePage() {
  const [stats, setStats] = useState<CacheStats | null>(null);
  const [keys, setKeys] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [pattern, setPattern] = useState("");

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsRes, keysRes] = await Promise.all([
        cacheApi.stats(),
        cacheApi.keys(),
      ]);
      setStats(statsRes.data);
      setKeys(keysRes.data.keys || []);
    } catch (err) {
      console.error("Failed to load cache data:", err);
    } finally {
      setLoading(false);
    }
  };

  const searchKeys = async () => {
    try {
      const res = await cacheApi.keys(pattern || undefined);
      setKeys(res.data.keys || []);
    } catch (err) {
      console.error("Failed to search keys:", err);
    }
  };

  const deleteKey = async (key: string) => {
    if (!confirm(`Delete cache key "${key}"?`)) return;
    try {
      await cacheApi.delete(key);
      loadData();
    } catch (err) {
      console.error("Failed to delete key:", err);
    }
  };

  const clearCache = async () => {
    if (!confirm("Are you sure you want to clear the entire cache?")) return;
    try {
      await cacheApi.clear();
      loadData();
    } catch (err) {
      console.error("Failed to clear cache:", err);
    }
  };

  const cleanupExpired = async () => {
    try {
      await cacheApi.cleanup();
      loadData();
    } catch (err) {
      console.error("Failed to cleanup:", err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Cache Manager</h1>
          <p className="text-gray-500 mt-1">
            Monitor and manage the in-memory cache
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={cleanupExpired}
            className="flex items-center gap-2 px-4 py-2 bg-yellow-100 text-yellow-700 rounded-lg hover:bg-yellow-200"
          >
            <Clock className="w-4 h-4" />
            Cleanup Expired
          </button>
          <button
            onClick={clearCache}
            className="flex items-center gap-2 px-4 py-2 bg-red-100 text-red-700 rounded-lg hover:bg-red-200"
          >
            <Trash2 className="w-4 h-4" />
            Clear All
          </button>
          <button
            onClick={loadData}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <Key className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Entries</p>
                <p className="text-xl font-bold text-gray-900">
                  {stats.total_entries} / {stats.max_size}
                </p>
              </div>
            </div>
            <div className="mt-3">
              <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-blue-500 rounded-full"
                  style={{ width: `${stats.utilization * 100}%` }}
                />
              </div>
              <p className="text-xs text-gray-500 mt-1">
                {(stats.utilization * 100).toFixed(1)}% used
              </p>
            </div>
          </div>

          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                <BarChart3 className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Hit Rate</p>
                <p className="text-xl font-bold text-gray-900">
                  {(stats.hit_rate * 100).toFixed(1)}%
                </p>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-3">
              {stats.hits} hits / {stats.misses} misses
            </p>
          </div>

          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                <Zap className="w-5 h-5 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Evictions</p>
                <p className="text-xl font-bold text-gray-900">
                  {stats.evictions}
                </p>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-3">
              Items removed due to size limit
            </p>
          </div>

          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                <Clock className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Default TTL</p>
                <p className="text-xl font-bold text-gray-900">
                  {stats.default_ttl}s
                </p>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-3">
              Time-to-live for entries
            </p>
          </div>
        </div>
      )}

      {/* Keys Search */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Cache Keys</h2>
        <div className="flex gap-4 mb-4">
          <input
            type="text"
            value={pattern}
            onChange={(e) => setPattern(e.target.value)}
            placeholder="Search pattern (e.g., plan:*)"
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg"
            onKeyDown={(e) => e.key === "Enter" && searchKeys()}
          />
          <button
            onClick={searchKeys}
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
          >
            Search
          </button>
        </div>

        {/* Keys List */}
        <div className="max-h-96 overflow-auto">
          {loading ? (
            <p className="text-center text-gray-500 py-8">Loading...</p>
          ) : keys.length === 0 ? (
            <p className="text-center text-gray-500 py-8">
              No cache keys found
            </p>
          ) : (
            <div className="space-y-2">
              {keys.map((key) => (
                <div
                  key={key}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100"
                >
                  <code className="text-sm font-mono">{key}</code>
                  <button
                    onClick={() => deleteKey(key)}
                    className="p-1 text-red-600 hover:bg-red-100 rounded"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
