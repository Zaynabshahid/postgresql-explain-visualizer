"use client";

import { useState, useEffect } from "react";
import {
  Database,
  Play,
  Loader2,
  AlertTriangle,
  CheckCircle,
  ChevronRight,
  ChevronDown,
  Lightbulb,
  Zap,
  AlertCircle,
  RefreshCw,
  FileCode,
} from "lucide-react";
import { targetApi, legacyApi, planApi } from "@/lib/api";

interface PlanNode {
  "Node Type": string;
  "Relation Name"?: string;
  "Total Cost"?: number;
  "Startup Cost"?: number;
  "Plan Rows"?: number;
  "Plan Width"?: number;
  "Actual Total Time"?: number;
  "Actual Rows"?: number;
  "Actual Loops"?: number;
  Filter?: string;
  "Index Name"?: string;
  "Index Cond"?: string;
  Plans?: PlanNode[];
  [key: string]: any;
}

interface AnalysisData {
  hotspots: any;
  indexSuggestions: any;
  anomalies: any;
  rewrites: any;
}

export default function ExplainPage() {
  const [query, setQuery] = useState(
    "SELECT * FROM pg_catalog.pg_tables LIMIT 10",
  );
  const [analyze, setAnalyze] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [targets, setTargets] = useState<any[]>([]);
  const [selectedTarget, setSelectedTarget] = useState<string>("");
  const [saveToStore, setSaveToStore] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>("tree");
  const [analysis, setAnalysis] = useState<AnalysisData>({
    hotspots: null,
    indexSuggestions: null,
    anomalies: null,
    rewrites: null,
  });
  const [analysisLoading, setAnalysisLoading] = useState(false);

  useEffect(() => {
    loadTargets();
  }, []);

  const loadTargets = async () => {
    try {
      const res = await targetApi.list();
      setTargets(res.data.targets || []);
    } catch (err) {
      console.error("Failed to load targets:", err);
    }
  };

  const runExplain = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    setSaveSuccess(null);

    try {
      let res;
      if (selectedTarget) {
        // Run on specific target
        res = await targetApi.explain(selectedTarget, query);
      } else {
        // Run on default connection
        res = await legacyApi.explain({ query, analyze });
      }
      setResult(res.data);

      // Optionally save to plan store
      if (saveToStore && res.data.plan) {
        try {
          // PostgreSQL returns plan as array, extract the first element
          const planToSave = Array.isArray(res.data.plan)
            ? res.data.plan[0]
            : res.data.plan;

          const saveRes = await planApi.ingest({
            plan: planToSave,
            query_text: query,
            server_id: selectedTarget || "default",
            tags: ["from-ui"],
          });
          setSaveSuccess(`Plan saved to store! ID: ${saveRes.data.plan_id}`);
        } catch (err: any) {
          console.warn("Failed to save plan to store:", err);
          setError(
            `Query executed but failed to save: ${err.response?.data?.detail || err.message}`,
          );
        }
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail || err.message || "Failed to run EXPLAIN",
      );
    } finally {
      setLoading(false);
    }
  };

  const runAnalysis = async () => {
    if (!result?.plan) return;

    setAnalysisLoading(true);
    const plan = Array.isArray(result.plan) ? result.plan[0] : result.plan;

    try {
      const [hotspotsRes, indexRes, anomaliesRes, rewritesRes] =
        await Promise.allSettled([
          legacyApi.hotspots({ plan }),
          legacyApi.indexSuggestions({ query, plan }),
          legacyApi.anomalies({ plan, query }),
          legacyApi.rewrite({ query }),
        ]);

      setAnalysis({
        hotspots:
          hotspotsRes.status === "fulfilled" ? hotspotsRes.value.data : null,
        indexSuggestions:
          indexRes.status === "fulfilled" ? indexRes.value.data : null,
        anomalies:
          anomaliesRes.status === "fulfilled" ? anomaliesRes.value.data : null,
        rewrites:
          rewritesRes.status === "fulfilled" ? rewritesRes.value.data : null,
      });
    } catch (err) {
      console.error("Failed to run analysis:", err);
    } finally {
      setAnalysisLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Query Explain</h1>
        <p className="text-gray-500 mt-1">
          Analyze PostgreSQL query execution plans
        </p>
      </div>

      {/* Query Input */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="space-y-4">
          {/* Target Selector */}
          <div className="flex gap-4 items-end">
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Database Connection
              </label>
              <select
                value={selectedTarget}
                onChange={(e) => setSelectedTarget(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              >
                <option value="">Default Connection</option>
                {targets.map((t) => (
                  <option key={t.target_id} value={t.target_id}>
                    {t.name} ({t.host}:{t.port}/{t.database})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={analyze}
                  onChange={(e) => setAnalyze(e.target.checked)}
                  className="rounded"
                />
                <span className="text-sm">ANALYZE</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={saveToStore}
                  onChange={(e) => setSaveToStore(e.target.checked)}
                  className="rounded"
                />
                <span className="text-sm">Save to Store</span>
              </label>
            </div>
          </div>

          {/* SQL Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              SQL Query
            </label>
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter your SQL query here..."
              className="w-full h-32 px-4 py-3 border border-gray-300 rounded-lg font-mono text-sm resize-y"
            />
          </div>

          {/* Run Button */}
          <div className="flex justify-end">
            <button
              onClick={runExplain}
              disabled={loading || !query.trim()}
              className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Play className="w-4 h-4" />
              )}
              {loading ? "Running..." : "Run EXPLAIN"}
            </button>
          </div>
        </div>
      </div>

      {/* Success Message */}
      {saveSuccess && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4 flex items-start gap-3">
          <CheckCircle className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="font-medium text-green-800">Saved!</h3>
            <p className="text-green-700 text-sm mt-1">{saveSuccess}</p>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="font-medium text-red-800">Error</h3>
            <p className="text-red-700 text-sm mt-1">{error}</p>
          </div>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Summary */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">
                Execution Summary
              </h2>
              <button
                onClick={runAnalysis}
                disabled={analysisLoading}
                className="flex items-center gap-2 px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50 text-sm"
              >
                {analysisLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Lightbulb className="w-4 h-4" />
                )}
                {analysisLoading ? "Analyzing..." : "Get Hints & Suggestions"}
              </button>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm text-gray-500">Total Cost</p>
                <p className="text-xl font-bold text-gray-900">
                  {(Array.isArray(result.plan)
                    ? result.plan[0]?.Plan?.["Total Cost"]
                    : result.plan?.Plan?.["Total Cost"]
                  )?.toFixed(2) || "N/A"}
                </p>
              </div>
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm text-gray-500">Estimated Rows</p>
                <p className="text-xl font-bold text-gray-900">
                  {(Array.isArray(result.plan)
                    ? result.plan[0]?.Plan?.["Plan Rows"]
                    : result.plan?.Plan?.["Plan Rows"]) || "N/A"}
                </p>
              </div>
              {(Array.isArray(result.plan)
                ? result.plan[0]?.["Planning Time"]
                : result.plan?.["Planning Time"]) && (
                <div className="bg-gray-50 p-4 rounded-lg">
                  <p className="text-sm text-gray-500">Planning Time</p>
                  <p className="text-xl font-bold text-gray-900">
                    {Array.isArray(result.plan)
                      ? result.plan[0]["Planning Time"]
                      : result.plan["Planning Time"]}{" "}
                    ms
                  </p>
                </div>
              )}
              {(Array.isArray(result.plan)
                ? result.plan[0]?.["Execution Time"]
                : result.plan?.["Execution Time"]) && (
                <div className="bg-gray-50 p-4 rounded-lg">
                  <p className="text-sm text-gray-500">Execution Time</p>
                  <p className="text-xl font-bold text-gray-900">
                    {Array.isArray(result.plan)
                      ? result.plan[0]["Execution Time"]
                      : result.plan["Execution Time"]}{" "}
                    ms
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Tabs */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
            {/* Tab Headers */}
            <div className="flex border-b border-gray-200 bg-gray-50">
              <button
                onClick={() => setActiveTab("tree")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "tree"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <ChevronRight className="w-4 h-4" />
                Plan Tree
              </button>
              <button
                onClick={() => setActiveTab("hotspots")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "hotspots"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <Zap className="w-4 h-4" />
                Hotspots
                {analysis.hotspots?.hotspots?.length > 0 && (
                  <span className="bg-red-100 text-red-700 text-xs px-2 py-0.5 rounded-full">
                    {analysis.hotspots.hotspots.length}
                  </span>
                )}
              </button>
              <button
                onClick={() => setActiveTab("indexes")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "indexes"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <Lightbulb className="w-4 h-4" />
                Index Hints
                {analysis.indexSuggestions?.count > 0 && (
                  <span className="bg-yellow-100 text-yellow-700 text-xs px-2 py-0.5 rounded-full">
                    {analysis.indexSuggestions.count}
                  </span>
                )}
              </button>
              <button
                onClick={() => setActiveTab("anomalies")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "anomalies"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <AlertCircle className="w-4 h-4" />
                Anomalies
                {analysis.anomalies?.count > 0 && (
                  <span className="bg-orange-100 text-orange-700 text-xs px-2 py-0.5 rounded-full">
                    {analysis.anomalies.count}
                  </span>
                )}
              </button>
              <button
                onClick={() => setActiveTab("rewrites")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "rewrites"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <FileCode className="w-4 h-4" />
                Query Rewrites
                {analysis.rewrites?.count > 0 && (
                  <span className="bg-green-100 text-green-700 text-xs px-2 py-0.5 rounded-full">
                    {analysis.rewrites.count}
                  </span>
                )}
              </button>
              <button
                onClick={() => setActiveTab("json")}
                className={`px-4 py-3 text-sm font-medium flex items-center gap-2 ${
                  activeTab === "json"
                    ? "text-blue-600 border-b-2 border-blue-600 bg-white"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <Database className="w-4 h-4" />
                Raw JSON
              </button>
            </div>

            {/* Tab Content */}
            <div className="p-6">
              {/* Plan Tree Tab */}
              {activeTab === "tree" && (
                <div>
                  {(Array.isArray(result.plan)
                    ? result.plan[0]?.Plan
                    : result.plan?.Plan) && (
                    <PlanNodeComponent
                      node={
                        Array.isArray(result.plan)
                          ? result.plan[0].Plan
                          : result.plan.Plan
                      }
                      depth={0}
                    />
                  )}
                </div>
              )}

              {/* Hotspots Tab */}
              {activeTab === "hotspots" && (
                <div>
                  {!analysis.hotspots ? (
                    <div className="text-center py-8 text-gray-500">
                      <Zap className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                      <p>Click "Get Hints & Suggestions" to analyze hotspots</p>
                    </div>
                  ) : analysis.hotspots.hotspots?.length === 0 ? (
                    <div className="text-center py-8 text-green-600">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3" />
                      <p className="font-medium">
                        No performance hotspots detected!
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {analysis.hotspots.hotspots?.map(
                        (hotspot: any, idx: number) => (
                          <div
                            key={idx}
                            className="border border-red-200 bg-red-50 rounded-lg p-4"
                          >
                            <div className="flex items-start gap-3">
                              <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
                              <div className="flex-1">
                                <h4 className="font-medium text-red-800">
                                  {hotspot.node_type}
                                </h4>
                                {hotspot.table && (
                                  <p className="text-sm text-red-700">
                                    Table: {hotspot.table}
                                  </p>
                                )}
                                <p className="text-sm text-red-600 mt-1">
                                  {hotspot.issue}
                                </p>
                                <div className="mt-2 flex gap-4 text-xs text-red-500">
                                  <span>Cost: {hotspot.cost?.toFixed(2)}</span>
                                  <span>Rows: {hotspot.rows}</span>
                                  {hotspot.time && (
                                    <span>Time: {hotspot.time}ms</span>
                                  )}
                                </div>
                              </div>
                            </div>
                          </div>
                        ),
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Index Hints Tab */}
              {activeTab === "indexes" && (
                <div>
                  {!analysis.indexSuggestions ? (
                    <div className="text-center py-8 text-gray-500">
                      <Lightbulb className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                      <p>
                        Click "Get Hints & Suggestions" to get index
                        recommendations
                      </p>
                    </div>
                  ) : analysis.indexSuggestions.count === 0 ? (
                    <div className="text-center py-8 text-green-600">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3" />
                      <p className="font-medium">
                        No index suggestions - your query is well optimized!
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-700">
                        Estimated total cost reduction:{" "}
                        <strong>
                          {analysis.indexSuggestions.total_estimated_reduction?.toFixed(
                            2,
                          )}
                          %
                        </strong>
                      </div>
                      {analysis.indexSuggestions.suggestions?.map(
                        (suggestion: any, idx: number) => (
                          <div
                            key={idx}
                            className="border border-yellow-200 bg-yellow-50 rounded-lg p-4"
                          >
                            <div className="flex items-start gap-3">
                              <Lightbulb className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
                              <div className="flex-1">
                                <h4 className="font-medium text-yellow-800">
                                  {suggestion.type}
                                </h4>
                                <p className="text-sm text-yellow-700 mt-1">
                                  {suggestion.reason}
                                </p>
                                {suggestion.suggested_index && (
                                  <pre className="mt-2 bg-gray-900 text-green-400 p-3 rounded text-xs overflow-x-auto">
                                    {suggestion.suggested_index}
                                  </pre>
                                )}
                                <div className="mt-2 flex gap-4 text-xs text-yellow-600">
                                  <span>Table: {suggestion.table}</span>
                                  <span>Impact: {suggestion.impact}</span>
                                  <span>
                                    Est. Reduction:{" "}
                                    {suggestion.estimated_cost_reduction}%
                                  </span>
                                </div>
                              </div>
                            </div>
                          </div>
                        ),
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Anomalies Tab */}
              {activeTab === "anomalies" && (
                <div>
                  {!analysis.anomalies ? (
                    <div className="text-center py-8 text-gray-500">
                      <AlertCircle className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                      <p>Click "Get Hints & Suggestions" to detect anomalies</p>
                    </div>
                  ) : analysis.anomalies.count === 0 ? (
                    <div className="text-center py-8 text-green-600">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3" />
                      <p className="font-medium">No anomalies detected!</p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div className="grid grid-cols-3 gap-4 mb-4">
                        <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-center">
                          <p className="text-2xl font-bold text-red-600">
                            {analysis.anomalies.severity_breakdown?.high || 0}
                          </p>
                          <p className="text-xs text-red-500">High Severity</p>
                        </div>
                        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 text-center">
                          <p className="text-2xl font-bold text-yellow-600">
                            {analysis.anomalies.severity_breakdown?.medium || 0}
                          </p>
                          <p className="text-xs text-yellow-500">
                            Medium Severity
                          </p>
                        </div>
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-center">
                          <p className="text-2xl font-bold text-blue-600">
                            {analysis.anomalies.severity_breakdown?.low || 0}
                          </p>
                          <p className="text-xs text-blue-500">Low Severity</p>
                        </div>
                      </div>
                      {analysis.anomalies.anomalies?.map(
                        (anomaly: any, idx: number) => (
                          <div
                            key={idx}
                            className={`border rounded-lg p-4 ${
                              anomaly.severity === "high"
                                ? "border-red-200 bg-red-50"
                                : anomaly.severity === "medium"
                                  ? "border-yellow-200 bg-yellow-50"
                                  : "border-blue-200 bg-blue-50"
                            }`}
                          >
                            <div className="flex items-start gap-3">
                              <AlertCircle
                                className={`w-5 h-5 flex-shrink-0 mt-0.5 ${
                                  anomaly.severity === "high"
                                    ? "text-red-500"
                                    : anomaly.severity === "medium"
                                      ? "text-yellow-500"
                                      : "text-blue-500"
                                }`}
                              />
                              <div className="flex-1">
                                <div className="flex items-center gap-2">
                                  <h4 className="font-medium text-gray-800">
                                    {anomaly.type}
                                  </h4>
                                  <span
                                    className={`text-xs px-2 py-0.5 rounded ${
                                      anomaly.severity === "high"
                                        ? "bg-red-200 text-red-700"
                                        : anomaly.severity === "medium"
                                          ? "bg-yellow-200 text-yellow-700"
                                          : "bg-blue-200 text-blue-700"
                                    }`}
                                  >
                                    {anomaly.severity}
                                  </span>
                                </div>
                                <p className="text-sm text-gray-600 mt-1">
                                  {anomaly.description}
                                </p>
                                {anomaly.recommendation && (
                                  <p className="text-sm text-gray-700 mt-2 font-medium">
                                    💡 {anomaly.recommendation}
                                  </p>
                                )}
                              </div>
                            </div>
                          </div>
                        ),
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Query Rewrites Tab */}
              {activeTab === "rewrites" && (
                <div>
                  {!analysis.rewrites ? (
                    <div className="text-center py-8 text-gray-500">
                      <FileCode className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                      <p>
                        Click "Get Hints & Suggestions" to get query rewrite
                        suggestions
                      </p>
                    </div>
                  ) : analysis.rewrites.count === 0 ? (
                    <div className="text-center py-8 text-green-600">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3" />
                      <p className="font-medium">
                        No query rewrites suggested - your query looks good!
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {analysis.rewrites.rewrites?.map(
                        (rewrite: any, idx: number) => (
                          <div
                            key={idx}
                            className="border border-green-200 bg-green-50 rounded-lg p-4"
                          >
                            <div className="flex items-start gap-3">
                              <FileCode className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                              <div className="flex-1">
                                <h4 className="font-medium text-green-800">
                                  {rewrite.type}
                                </h4>
                                <p className="text-sm text-green-700 mt-1">
                                  {rewrite.explanation}
                                </p>
                                {rewrite.rewritten_query && (
                                  <pre className="mt-2 bg-gray-900 text-green-400 p-3 rounded text-xs overflow-x-auto">
                                    {rewrite.rewritten_query}
                                  </pre>
                                )}
                                <div className="mt-2 text-xs text-green-600">
                                  Confidence:{" "}
                                  {(rewrite.confidence * 100).toFixed(0)}%
                                </div>
                              </div>
                            </div>
                          </div>
                        ),
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Raw JSON Tab */}
              {activeTab === "json" && (
                <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-auto text-sm max-h-96">
                  {JSON.stringify(result.plan, null, 2)}
                </pre>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function PlanNodeComponent({ node, depth }: { node: PlanNode; depth: number }) {
  const [expanded, setExpanded] = useState(true);
  const hasChildren = node.Plans && node.Plans.length > 0;

  const getNodeColor = (nodeType: string) => {
    if (nodeType.includes("Seq Scan")) return "border-l-red-500 bg-red-50";
    if (nodeType.includes("Index")) return "border-l-green-500 bg-green-50";
    if (nodeType.includes("Hash")) return "border-l-blue-500 bg-blue-50";
    if (nodeType.includes("Nested Loop"))
      return "border-l-yellow-500 bg-yellow-50";
    if (nodeType.includes("Sort")) return "border-l-purple-500 bg-purple-50";
    if (nodeType.includes("Aggregate")) return "border-l-pink-500 bg-pink-50";
    return "border-l-gray-500 bg-gray-50";
  };

  return (
    <div className={`${depth > 0 ? "ml-6 mt-2" : ""}`}>
      <div
        className={`border-l-4 rounded-lg p-4 ${getNodeColor(node["Node Type"])}`}
      >
        <div className="flex items-start gap-2">
          {hasChildren && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="mt-1 text-gray-500 hover:text-gray-700"
            >
              {expanded ? (
                <ChevronDown className="w-4 h-4" />
              ) : (
                <ChevronRight className="w-4 h-4" />
              )}
            </button>
          )}
          <div className="flex-1">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-gray-900">
                {node["Node Type"]}
              </span>
              {node["Relation Name"] && (
                <span className="text-sm bg-white px-2 py-0.5 rounded border">
                  {node["Relation Name"]}
                </span>
              )}
              {node["Index Name"] && (
                <span className="text-sm bg-green-100 text-green-700 px-2 py-0.5 rounded">
                  {node["Index Name"]}
                </span>
              )}
            </div>

            <div className="mt-2 grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
              <div>
                <span className="text-gray-500">Cost: </span>
                <span className="font-medium text-gray-900">
                  {node["Startup Cost"]?.toFixed(2)}..
                  {node["Total Cost"]?.toFixed(2)}
                </span>
              </div>
              <div>
                <span className="text-gray-500">Rows: </span>
                <span className="font-medium text-gray-900">
                  {node["Plan Rows"]}
                </span>
              </div>
              {node["Actual Total Time"] !== undefined && (
                <div>
                  <span className="text-gray-500">Actual Time: </span>
                  <span className="font-medium text-gray-900">
                    {node["Actual Total Time"]?.toFixed(3)} ms
                  </span>
                </div>
              )}
              {node["Actual Rows"] !== undefined && (
                <div>
                  <span className="text-gray-500">Actual Rows: </span>
                  <span className="font-medium text-gray-900">
                    {node["Actual Rows"]}
                  </span>
                </div>
              )}
            </div>

            {node.Filter && (
              <div className="mt-2 text-sm">
                <span className="text-gray-500">Filter: </span>
                <code className="bg-white px-2 py-0.5 rounded">
                  {node.Filter}
                </code>
              </div>
            )}

            {node["Index Cond"] && (
              <div className="mt-1 text-sm">
                <span className="text-gray-500">Index Cond: </span>
                <code className="bg-white px-2 py-0.5 rounded">
                  {node["Index Cond"]}
                </code>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Children */}
      {hasChildren && expanded && (
        <div className="border-l-2 border-gray-300 ml-2">
          {node.Plans!.map((child, idx) => (
            <PlanNodeComponent key={idx} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}
