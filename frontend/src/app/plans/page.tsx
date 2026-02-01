"use client";

import { useEffect, useState } from "react";
import {
  FileJson,
  Trash2,
  Eye,
  Hash,
  Search,
  RefreshCw,
  Plus,
  GitCompare,
  Trash,
  CheckSquare,
} from "lucide-react";
import { planApi } from "@/lib/api";

interface StoredPlan {
  plan_id: string;
  fingerprint: string;
  query_text?: string;
  total_cost: number;
  node_count: number;
  server_id?: string;
  database_name?: string;
  tags: string[];
  created_at: string;
}

interface PlanStats {
  total_plans: number;
  unique_fingerprints: number;
  unique_servers: number;
  unique_tags: number;
}

export default function PlansPage() {
  const [plans, setPlans] = useState<StoredPlan[]>([]);
  const [stats, setStats] = useState<PlanStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedPlan, setSelectedPlan] = useState<any>(null);
  const [showIngestModal, setShowIngestModal] = useState(false);
  const [showCompareModal, setShowCompareModal] = useState(false);
  const [searchTag, setSearchTag] = useState("");
  const [selectedForCompare, setSelectedForCompare] = useState<string[]>([]);
  const [compareMode, setCompareMode] = useState(false);

  useEffect(() => {
    loadPlans();
    loadStats();
  }, []);

  const loadPlans = async (tag?: string) => {
    setLoading(true);
    try {
      const res = await planApi.list({ limit: 50, tag: tag || undefined });
      setPlans(res.data.plans || []);
    } catch (err) {
      console.error("Failed to load plans:", err);
    } finally {
      setLoading(false);
    }
  };

  const loadStats = async () => {
    try {
      const res = await planApi.stats();
      setStats(res.data);
    } catch (err) {
      console.error("Failed to load stats:", err);
    }
  };

  const deletePlan = async (planId: string) => {
    if (!confirm("Are you sure you want to delete this plan?")) return;
    try {
      await planApi.delete(planId);
      loadPlans();
      loadStats();
    } catch (err) {
      console.error("Failed to delete plan:", err);
    }
  };

  const viewPlan = async (planId: string) => {
    try {
      const res = await planApi.get(planId);
      setSelectedPlan(res.data);
    } catch (err) {
      console.error("Failed to load plan:", err);
    }
  };

  const toggleCompareSelection = (planId: string) => {
    if (selectedForCompare.includes(planId)) {
      setSelectedForCompare(selectedForCompare.filter((id) => id !== planId));
    } else if (selectedForCompare.length < 2) {
      setSelectedForCompare([...selectedForCompare, planId]);
    }
  };

  const cleanupPlans = async () => {
    if (!confirm("This will remove expired plans. Continue?")) return;
    try {
      await planApi.cleanup();
      loadPlans();
      loadStats();
    } catch (err) {
      console.error("Failed to cleanup plans:", err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Plan Manager</h1>
          <p className="text-gray-500 mt-1">
            Store, search, and analyze query plans
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={cleanupPlans}
            className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
            title="Cleanup expired plans"
          >
            <Trash className="w-4 h-4" />
          </button>
          <button
            onClick={() => {
              setCompareMode(!compareMode);
              setSelectedForCompare([]);
            }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
              compareMode
                ? "bg-purple-600 text-white hover:bg-purple-700"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            <GitCompare className="w-4 h-4" />
            {compareMode ? "Cancel Compare" : "Compare Plans"}
          </button>
          <button
            onClick={() => setShowIngestModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            <Plus className="w-4 h-4" />
            Ingest Plan
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <p className="text-sm text-gray-500">Total Plans</p>
            <p className="text-2xl font-bold text-gray-900">
              {stats.total_plans}
            </p>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <p className="text-sm text-gray-500">Unique Fingerprints</p>
            <p className="text-2xl font-bold text-gray-900">
              {stats.unique_fingerprints}
            </p>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <p className="text-sm text-gray-500">Servers</p>
            <p className="text-2xl font-bold text-gray-900">
              {stats.unique_servers}
            </p>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <p className="text-sm text-gray-500">Tags</p>
            <p className="text-2xl font-bold text-gray-900">
              {stats.unique_tags}
            </p>
          </div>
        </div>
      )}

      {/* Search */}
      <div className="flex gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
          <input
            type="text"
            placeholder="Filter by tag..."
            value={searchTag}
            onChange={(e) => setSearchTag(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadPlans(searchTag)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
        <button
          onClick={() => loadPlans(searchTag)}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
        >
          <RefreshCw className="w-5 h-5" />
        </button>
      </div>

      {/* Compare Selection Bar */}
      {compareMode && (
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <GitCompare className="w-5 h-5 text-purple-600" />
            <span className="text-purple-800">
              {selectedForCompare.length === 0
                ? "Select 2 plans to compare"
                : `${selectedForCompare.length}/2 plans selected`}
            </span>
          </div>
          <button
            onClick={() => setShowCompareModal(true)}
            disabled={selectedForCompare.length !== 2}
            className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Compare Selected
          </button>
        </div>
      )}

      {/* Plans Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              {compareMode && (
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                  Select
                </th>
              )}
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Plan ID
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Query
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Cost
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Nodes
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Server
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Tags
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Created
              </th>
              <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {loading ? (
              <tr>
                <td
                  colSpan={compareMode ? 9 : 8}
                  className="px-4 py-8 text-center text-gray-500"
                >
                  Loading...
                </td>
              </tr>
            ) : plans.length === 0 ? (
              <tr>
                <td
                  colSpan={compareMode ? 9 : 8}
                  className="px-4 py-8 text-center text-gray-500"
                >
                  No plans found. Ingest your first plan to get started.
                </td>
              </tr>
            ) : (
              plans.map((plan) => (
                <tr
                  key={plan.plan_id}
                  className={`hover:bg-gray-50 ${
                    selectedForCompare.includes(plan.plan_id)
                      ? "bg-purple-50"
                      : ""
                  }`}
                >
                  {compareMode && (
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selectedForCompare.includes(plan.plan_id)}
                        onChange={() => toggleCompareSelection(plan.plan_id)}
                        disabled={
                          !selectedForCompare.includes(plan.plan_id) &&
                          selectedForCompare.length >= 2
                        }
                        className="rounded border-gray-300 text-purple-600 focus:ring-purple-500"
                      />
                    </td>
                  )}
                  <td className="px-4 py-3">
                    <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                      {plan.plan_id.slice(0, 12)}...
                    </code>
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <p className="text-sm text-gray-900 truncate">
                      {plan.query_text || "No query text"}
                    </p>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    {plan.total_cost.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    {plan.node_count}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-500">
                    {plan.server_id || "-"}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">
                      {plan.tags?.slice(0, 2).map((tag) => (
                        <span
                          key={tag}
                          className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-500">
                    {new Date(plan.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button
                        onClick={() => viewPlan(plan.plan_id)}
                        className="p-1 text-blue-600 hover:bg-blue-50 rounded"
                        title="View Plan"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => deletePlan(plan.plan_id)}
                        className="p-1 text-red-600 hover:bg-red-50 rounded"
                        title="Delete Plan"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Plan Detail Modal */}
      {selectedPlan && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-4xl w-full max-h-[80vh] overflow-hidden">
            <div className="p-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-lg font-semibold">Plan Details</h2>
              <button
                onClick={() => setSelectedPlan(null)}
                className="text-gray-500 hover:text-gray-700"
              >
                ✕
              </button>
            </div>
            <div className="p-4 overflow-auto max-h-[60vh]">
              <pre className="text-xs bg-gray-100 p-4 rounded-lg overflow-auto">
                {JSON.stringify(selectedPlan, null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* Compare Modal */}
      {showCompareModal && selectedForCompare.length === 2 && (
        <ComparePlansModal
          planIdA={selectedForCompare[0]}
          planIdB={selectedForCompare[1]}
          onClose={() => {
            setShowCompareModal(false);
            setSelectedForCompare([]);
            setCompareMode(false);
          }}
        />
      )}

      {/* Ingest Modal */}
      {showIngestModal && (
        <IngestPlanModal
          onClose={() => setShowIngestModal(false)}
          onSuccess={() => {
            setShowIngestModal(false);
            loadPlans();
            loadStats();
          }}
        />
      )}
    </div>
  );
}

function ComparePlansModal({
  planIdA,
  planIdB,
  onClose,
}: {
  planIdA: string;
  planIdB: string;
  onClose: () => void;
}) {
  const [loading, setLoading] = useState(true);
  const [comparison, setComparison] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    compareThePlans();
  }, [planIdA, planIdB]);

  const compareThePlans = async () => {
    setLoading(true);
    setError("");
    try {
      // First, fetch both plans
      const [planARes, planBRes] = await Promise.all([
        planApi.get(planIdA),
        planApi.get(planIdB),
      ]);

      const planA = planARes.data;
      const planB = planBRes.data;

      // Use the diff endpoint which compares two plan objects
      const res = await planApi.diff({
        plan_a: planA.raw_plan || planA.normalized_plan?.raw_plan || planA,
        plan_b: planB.raw_plan || planB.normalized_plan?.raw_plan || planB,
      });

      // Combine the diff result with plan metadata
      setComparison({
        plan_a: {
          plan_id: planIdA,
          total_cost: planA.total_cost,
          node_count: planA.node_count,
          query_text: planA.query_text,
        },
        plan_b: {
          plan_id: planIdB,
          total_cost: planB.total_cost,
          node_count: planB.node_count,
          query_text: planB.query_text,
        },
        differences: res.data.differences || [],
        cost_change:
          planA.total_cost && planB.total_cost
            ? ((planB.total_cost - planA.total_cost) / planA.total_cost) * 100
            : null,
        ...res.data,
      });
    } catch (err: any) {
      // Handle Pydantic validation errors (array of {type, loc, msg, input})
      const detail = err.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail.map((e: any) => e.msg || e.message).join(", "));
      } else if (typeof detail === "string") {
        setError(detail);
      } else if (typeof detail === "object" && detail?.msg) {
        setError(detail.msg);
      } else {
        setError(err.message || "Failed to compare plans");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-5xl w-full max-h-[85vh] overflow-hidden">
        <div className="p-4 border-b border-gray-200 flex justify-between items-center bg-purple-50">
          <div className="flex items-center gap-3">
            <GitCompare className="w-5 h-5 text-purple-600" />
            <h2 className="text-lg font-semibold text-purple-900">
              Plan Comparison
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-gray-500 hover:text-gray-700"
          >
            ✕
          </button>
        </div>
        <div className="p-4 overflow-auto max-h-[70vh]">
          {loading ? (
            <div className="text-center py-12 text-gray-500">
              Loading comparison...
            </div>
          ) : error ? (
            <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-lg">
              {error}
            </div>
          ) : comparison ? (
            <div className="space-y-6">
              {/* Summary Cards */}
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <h3 className="font-medium text-blue-800 mb-2">
                    Plan A: {planIdA.slice(0, 12)}...
                  </h3>
                  <div className="text-sm text-blue-700 space-y-1">
                    <p>
                      Cost: {comparison.plan_a?.total_cost?.toFixed(2) || "N/A"}
                    </p>
                    <p>Nodes: {comparison.plan_a?.node_count || "N/A"}</p>
                  </div>
                </div>
                <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                  <h3 className="font-medium text-green-800 mb-2">
                    Plan B: {planIdB.slice(0, 12)}...
                  </h3>
                  <div className="text-sm text-green-700 space-y-1">
                    <p>
                      Cost: {comparison.plan_b?.total_cost?.toFixed(2) || "N/A"}
                    </p>
                    <p>Nodes: {comparison.plan_b?.node_count || "N/A"}</p>
                  </div>
                </div>
              </div>

              {/* Differences */}
              {comparison.differences && (
                <div className="bg-white border border-gray-200 rounded-lg p-4">
                  <h3 className="font-medium text-gray-900 mb-3">
                    Key Differences
                  </h3>
                  {comparison.differences.length === 0 ? (
                    <p className="text-gray-500 text-sm">
                      No significant differences found.
                    </p>
                  ) : (
                    <ul className="space-y-2">
                      {comparison.differences.map((diff: any, idx: number) => (
                        <li
                          key={idx}
                          className="flex items-start gap-2 text-sm"
                        >
                          <span
                            className={`px-2 py-0.5 rounded text-xs ${
                              diff.type === "added"
                                ? "bg-green-100 text-green-700"
                                : diff.type === "removed"
                                  ? "bg-red-100 text-red-700"
                                  : "bg-yellow-100 text-yellow-700"
                            }`}
                          >
                            {diff.type}
                          </span>
                          <span className="text-gray-700">
                            {diff.description || diff.path}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              {/* Cost Comparison */}
              {comparison.cost_change !== undefined && (
                <div
                  className={`p-4 rounded-lg ${
                    comparison.cost_change > 0
                      ? "bg-red-50 border border-red-200"
                      : comparison.cost_change < 0
                        ? "bg-green-50 border border-green-200"
                        : "bg-gray-50 border border-gray-200"
                  }`}
                >
                  <p
                    className={`font-medium ${
                      comparison.cost_change > 0
                        ? "text-red-800"
                        : comparison.cost_change < 0
                          ? "text-green-800"
                          : "text-gray-800"
                    }`}
                  >
                    Cost Change: {comparison.cost_change > 0 ? "+" : ""}
                    {comparison.cost_change?.toFixed(2)}%
                    {comparison.cost_change > 0
                      ? " (Plan B is slower)"
                      : comparison.cost_change < 0
                        ? " (Plan B is faster)"
                        : " (No change)"}
                  </p>
                </div>
              )}

              {/* Raw Data */}
              <details className="bg-gray-50 border border-gray-200 rounded-lg">
                <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-700">
                  View Raw Comparison Data
                </summary>
                <pre className="p-4 text-xs overflow-auto max-h-64">
                  {JSON.stringify(comparison, null, 2)}
                </pre>
              </details>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function IngestPlanModal({
  onClose,
  onSuccess,
}: {
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [planJson, setPlanJson] = useState("");
  const [queryText, setQueryText] = useState("");
  const [serverId, setServerId] = useState("");
  const [tags, setTags] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    setLoading(true);
    setError("");
    try {
      const plan = JSON.parse(planJson);
      await planApi.ingest({
        plan,
        query_text: queryText || undefined,
        server_id: serverId || undefined,
        tags: tags ? tags.split(",").map((t) => t.trim()) : [],
      });
      onSuccess();
    } catch (err: any) {
      setError(
        err.response?.data?.detail || err.message || "Failed to ingest plan",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full">
        <div className="p-4 border-b border-gray-200 flex justify-between items-center">
          <h2 className="text-lg font-semibold">Ingest New Plan</h2>
          <button
            onClick={onClose}
            className="text-gray-500 hover:text-gray-700"
          >
            ✕
          </button>
        </div>
        <div className="p-4 space-y-4">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-2 rounded-lg text-sm">
              {error}
            </div>
          )}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Plan JSON (EXPLAIN FORMAT JSON output)
            </label>
            <textarea
              value={planJson}
              onChange={(e) => setPlanJson(e.target.value)}
              placeholder='{"Plan": {"Node Type": "Seq Scan", ...}}'
              className="w-full h-40 px-3 py-2 border border-gray-300 rounded-lg font-mono text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Query Text (optional)
            </label>
            <input
              type="text"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="SELECT * FROM users WHERE..."
              className="w-full px-3 py-2 border border-gray-300 rounded-lg"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Server ID (optional)
              </label>
              <input
                type="text"
                value={serverId}
                onChange={(e) => setServerId(e.target.value)}
                placeholder="prod-db-1"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Tags (comma-separated)
              </label>
              <input
                type="text"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="production, slow-query"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              />
            </div>
          </div>
        </div>
        <div className="p-4 border-t border-gray-200 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={loading || !planJson}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? "Ingesting..." : "Ingest Plan"}
          </button>
        </div>
      </div>
    </div>
  );
}
