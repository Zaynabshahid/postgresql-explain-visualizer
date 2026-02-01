"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  Database,
  FileJson,
  Zap,
  Plug,
  AlertCircle,
  CheckCircle,
} from "lucide-react";
import { healthApi, planApi, cacheApi, targetApi } from "@/lib/api";

interface DashboardStats {
  health: { status: string; loading: boolean };
  plans: { total: number; loading: boolean };
  cache: { hitRate: number; entries: number; loading: boolean };
  targets: { total: number; active: number; loading: boolean };
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    health: { status: "unknown", loading: true },
    plans: { total: 0, loading: true },
    cache: { hitRate: 0, entries: 0, loading: true },
    targets: { total: 0, active: 0, loading: true },
  });

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    // Load health
    try {
      const healthRes = await healthApi.quick();
      setStats((prev) => ({
        ...prev,
        health: { status: healthRes.data.status, loading: false },
      }));
    } catch {
      setStats((prev) => ({
        ...prev,
        health: { status: "error", loading: false },
      }));
    }

    // Load plans
    try {
      const planRes = await planApi.stats();
      setStats((prev) => ({
        ...prev,
        plans: { total: planRes.data.total_plans, loading: false },
      }));
    } catch {
      setStats((prev) => ({
        ...prev,
        plans: { total: 0, loading: false },
      }));
    }

    // Load cache
    try {
      const cacheRes = await cacheApi.stats();
      setStats((prev) => ({
        ...prev,
        cache: {
          hitRate: cacheRes.data.hit_rate * 100,
          entries: cacheRes.data.total_entries,
          loading: false,
        },
      }));
    } catch {
      setStats((prev) => ({
        ...prev,
        cache: { hitRate: 0, entries: 0, loading: false },
      }));
    }

    // Load targets
    try {
      const targetRes = await targetApi.stats();
      setStats((prev) => ({
        ...prev,
        targets: {
          total: targetRes.data.total_targets,
          active: targetRes.data.active_pools,
          loading: false,
        },
      }));
    } catch {
      setStats((prev) => ({
        ...prev,
        targets: { total: 0, active: 0, loading: false },
      }));
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">
          Overview of your PostgreSQL Explain Visualizer
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Health Status */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">System Health</p>
              {stats.health.loading ? (
                <p className="text-2xl font-bold text-gray-400">Loading...</p>
              ) : (
                <div className="flex items-center gap-2 mt-1">
                  {stats.health.status === "healthy" ? (
                    <>
                      <CheckCircle className="w-6 h-6 text-green-500" />
                      <span className="text-2xl font-bold text-green-600">
                        Healthy
                      </span>
                    </>
                  ) : (
                    <>
                      <AlertCircle className="w-6 h-6 text-red-500" />
                      <span className="text-2xl font-bold text-red-600">
                        Error
                      </span>
                    </>
                  )}
                </div>
              )}
            </div>
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <Activity className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </div>

        {/* Plans Count */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Stored Plans</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {stats.plans.loading ? "..." : stats.plans.total}
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <FileJson className="w-6 h-6 text-blue-600" />
            </div>
          </div>
        </div>

        {/* Cache Stats */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Cache Hit Rate</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {stats.cache.loading
                  ? "..."
                  : `${stats.cache.hitRate.toFixed(1)}%`}
              </p>
              <p className="text-xs text-gray-400">
                {stats.cache.entries} entries
              </p>
            </div>
            <div className="w-12 h-12 bg-yellow-100 rounded-lg flex items-center justify-center">
              <Zap className="w-6 h-6 text-yellow-600" />
            </div>
          </div>
        </div>

        {/* Targets */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">DB Connections</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {stats.targets.loading ? "..." : stats.targets.total}
              </p>
              <p className="text-xs text-gray-400">
                {stats.targets.active} active pools
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
              <Plug className="w-6 h-6 text-purple-600" />
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Quick Actions
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <a
            href="/explain"
            className="p-4 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors text-center"
          >
            <Database className="w-8 h-8 text-blue-600 mx-auto mb-2" />
            <span className="text-sm font-medium text-blue-900">
              Run EXPLAIN
            </span>
          </a>
          <a
            href="/plans"
            className="p-4 bg-green-50 rounded-lg hover:bg-green-100 transition-colors text-center"
          >
            <FileJson className="w-8 h-8 text-green-600 mx-auto mb-2" />
            <span className="text-sm font-medium text-green-900">
              View Plans
            </span>
          </a>
          <a
            href="/connectors"
            className="p-4 bg-purple-50 rounded-lg hover:bg-purple-100 transition-colors text-center"
          >
            <Plug className="w-8 h-8 text-purple-600 mx-auto mb-2" />
            <span className="text-sm font-medium text-purple-900">
              Add Connection
            </span>
          </a>
          <a
            href="/health"
            className="p-4 bg-yellow-50 rounded-lg hover:bg-yellow-100 transition-colors text-center"
          >
            <Activity className="w-8 h-8 text-yellow-600 mx-auto mb-2" />
            <span className="text-sm font-medium text-yellow-900">
              Check Health
            </span>
          </a>
        </div>
      </div>

      {/* Info Box */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-800 rounded-xl p-6 text-white">
        <h2 className="text-xl font-bold mb-2">
          Welcome to PG Explain Visualizer 2.0
        </h2>
        <p className="text-blue-100 mb-4">
          Analyze PostgreSQL query plans, store them for comparison, manage
          multiple database connections, and get intelligent suggestions for
          query optimization.
        </p>
        <div className="flex gap-4">
          <a
            href="/explain"
            className="px-4 py-2 bg-white text-blue-600 rounded-lg font-medium hover:bg-blue-50 transition-colors"
          >
            Start Analyzing
          </a>
          <a
            href="/connectors"
            className="px-4 py-2 bg-blue-700 text-white rounded-lg font-medium hover:bg-blue-600 transition-colors"
          >
            Setup Connection
          </a>
        </div>
      </div>
    </div>
  );
}
