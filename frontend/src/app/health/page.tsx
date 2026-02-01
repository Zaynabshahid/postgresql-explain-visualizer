"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  CheckCircle,
  XCircle,
  Clock,
  RefreshCw,
  Server,
  Database,
  Cpu,
  HardDrive,
} from "lucide-react";
import { healthApi } from "@/lib/api";

interface ComponentHealth {
  name: string;
  status: string;
  latency_ms: number;
  message?: string;
}

interface SystemHealth {
  status: string;
  timestamp: string;
  components: ComponentHealth[];
  uptime_seconds?: number;
}

export default function HealthPage() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(false);

  const loadHealth = async () => {
    try {
      setError(null);
      const res = await healthApi.full();
      setHealth(res.data);
    } catch (err: any) {
      setError(err.message || "Failed to load health status");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(loadHealth, 5000);
      return () => clearInterval(interval);
    }
  }, [autoRefresh]);

  const getStatusColor = (status: string) => {
    switch (status) {
      case "healthy":
        return "text-green-500";
      case "degraded":
        return "text-yellow-500";
      case "unhealthy":
        return "text-red-500";
      default:
        return "text-gray-500";
    }
  };

  const getStatusBg = (status: string) => {
    switch (status) {
      case "healthy":
        return "bg-green-100";
      case "degraded":
        return "bg-yellow-100";
      case "unhealthy":
        return "bg-red-100";
      default:
        return "bg-gray-100";
    }
  };

  const getComponentIcon = (name: string) => {
    switch (name.toLowerCase()) {
      case "api":
        return Server;
      case "database":
        return Database;
      case "analyzers":
        return Cpu;
      case "cache":
        return HardDrive;
      case "storage":
        return HardDrive;
      default:
        return Activity;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Health Monitor</h1>
          <p className="text-gray-500 mt-1">
            System health status and diagnostics
          </p>
        </div>
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded"
            />
            Auto-refresh (5s)
          </label>
          <button
            onClick={loadHealth}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
          {error}
        </div>
      )}

      {health && (
        <>
          {/* Overall Status */}
          <div className={`rounded-xl p-6 ${getStatusBg(health.status)}`}>
            <div className="flex items-center gap-4">
              {health.status === "healthy" ? (
                <CheckCircle className="w-12 h-12 text-green-500" />
              ) : (
                <XCircle className="w-12 h-12 text-red-500" />
              )}
              <div>
                <h2
                  className={`text-2xl font-bold ${getStatusColor(health.status)}`}
                >
                  System{" "}
                  {health.status.charAt(0).toUpperCase() +
                    health.status.slice(1)}
                </h2>
                <p className="text-gray-600 flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  Last checked: {new Date(health.timestamp).toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          {/* Components Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {(Array.isArray(health.components)
              ? health.components
              : Object.values(health.components || {})
            ).map((component: any) => {
              const Icon = getComponentIcon(component.name);
              return (
                <div
                  key={component.name}
                  className="bg-white rounded-xl shadow-sm p-6 border border-gray-200"
                >
                  <div className="flex items-center gap-3 mb-4">
                    <div
                      className={`w-10 h-10 rounded-lg flex items-center justify-center ${getStatusBg(component.status)}`}
                    >
                      <Icon
                        className={`w-5 h-5 ${getStatusColor(component.status)}`}
                      />
                    </div>
                    <div>
                      <h3 className="font-semibold text-gray-900 capitalize">
                        {component.name}
                      </h3>
                      <p
                        className={`text-sm ${getStatusColor(component.status)}`}
                      >
                        {component.status}
                      </p>
                    </div>
                  </div>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Latency</span>
                      <span className="font-medium text-gray-900">
                        {component.latency_ms?.toFixed(2) || 0} ms
                      </span>
                    </div>
                    {component.message && (
                      <p className="text-gray-600 text-xs mt-2">
                        {component.message}
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Quick Health Checks */}
          <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Quick Checks
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <HealthCheckButton
                label="Liveness"
                endpoint={() => healthApi.live()}
              />
              <HealthCheckButton
                label="Readiness"
                endpoint={() => healthApi.ready()}
              />
              <HealthCheckButton
                label="Baseline"
                endpoint={() => healthApi.baseline()}
              />
              <HealthCheckButton
                label="Summary"
                endpoint={() => healthApi.summary()}
              />
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function HealthCheckButton({
  label,
  endpoint,
}: {
  label: string;
  endpoint: () => Promise<any>;
}) {
  const [status, setStatus] = useState<
    "idle" | "loading" | "success" | "error"
  >("idle");
  const [result, setResult] = useState<any>(null);

  const runCheck = async () => {
    setStatus("loading");
    try {
      const res = await endpoint();
      setResult(res.data);
      setStatus("success");
    } catch {
      setStatus("error");
    }
  };

  return (
    <button
      onClick={runCheck}
      className={`p-4 rounded-lg text-center transition-colors ${
        status === "success"
          ? "bg-green-100 text-green-700"
          : status === "error"
            ? "bg-red-100 text-red-700"
            : "bg-gray-100 hover:bg-gray-200 text-gray-700"
      }`}
    >
      <div className="font-medium">{label}</div>
      <div className="text-xs mt-1">
        {status === "loading" && "Checking..."}
        {status === "success" && "✓ OK"}
        {status === "error" && "✗ Failed"}
        {status === "idle" && "Click to check"}
      </div>
    </button>
  );
}
