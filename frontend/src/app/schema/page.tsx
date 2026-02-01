"use client";

import { useEffect, useState } from "react";
import {
  Database,
  Table,
  Columns,
  Key,
  ChevronRight,
  ChevronDown,
  RefreshCw,
  Search,
  Hash,
  Type,
} from "lucide-react";
import { targetApi } from "@/lib/api";

interface Column {
  name: string;
  type: string;
  nullable: boolean;
  default: string | null;
  comment: string | null;
}

interface Index {
  name: string;
  columns: string[];
  is_unique: boolean;
  is_primary: boolean;
}

interface TableInfo {
  name: string;
  type: string;
  comment: string | null;
  column_count: number;
  columns: Column[];
  indexes: Index[];
}

interface SchemaData {
  target_id: string;
  target_name: string;
  database: string;
  schema: string;
  tables: TableInfo[];
  table_count: number;
}

export default function SchemaPage() {
  const [targets, setTargets] = useState<any[]>([]);
  const [selectedTarget, setSelectedTarget] = useState<string>("");
  const [schemas, setSchemas] = useState<string[]>([]);
  const [selectedSchema, setSelectedSchema] = useState<string>("public");
  const [schemaData, setSchemaData] = useState<SchemaData | null>(null);
  const [loading, setLoading] = useState(false);
  const [expandedTables, setExpandedTables] = useState<Set<string>>(new Set());
  const [searchTerm, setSearchTerm] = useState("");

  useEffect(() => {
    loadTargets();
  }, []);

  useEffect(() => {
    if (selectedTarget) {
      loadSchemas();
    }
  }, [selectedTarget]);

  useEffect(() => {
    if (selectedTarget && selectedSchema) {
      loadSchema();
    }
  }, [selectedTarget, selectedSchema]);

  const loadTargets = async () => {
    try {
      const res = await targetApi.list();
      setTargets(res.data.targets || []);
      if (res.data.targets?.length > 0) {
        setSelectedTarget(res.data.targets[0].target_id);
      }
    } catch (err) {
      console.error("Failed to load targets:", err);
    }
  };

  const loadSchemas = async () => {
    try {
      const res = await targetApi.schemas(selectedTarget);
      setSchemas(res.data.schemas || []);
    } catch (err) {
      console.error("Failed to load schemas:", err);
    }
  };

  const loadSchema = async () => {
    setLoading(true);
    try {
      const res = await targetApi.schema(selectedTarget, selectedSchema);
      setSchemaData(res.data);
    } catch (err) {
      console.error("Failed to load schema:", err);
    } finally {
      setLoading(false);
    }
  };

  const toggleTable = (tableName: string) => {
    const newExpanded = new Set(expandedTables);
    if (newExpanded.has(tableName)) {
      newExpanded.delete(tableName);
    } else {
      newExpanded.add(tableName);
    }
    setExpandedTables(newExpanded);
  };

  const filteredTables =
    schemaData?.tables.filter((table) =>
      table.name.toLowerCase().includes(searchTerm.toLowerCase()),
    ) || [];

  const getTypeColor = (type: string) => {
    if (
      type.includes("int") ||
      type.includes("numeric") ||
      type.includes("decimal")
    ) {
      return "text-blue-600 bg-blue-50";
    }
    if (type.includes("char") || type.includes("text")) {
      return "text-green-600 bg-green-50";
    }
    if (
      type.includes("timestamp") ||
      type.includes("date") ||
      type.includes("time")
    ) {
      return "text-purple-600 bg-purple-50";
    }
    if (type.includes("bool")) {
      return "text-orange-600 bg-orange-50";
    }
    if (type.includes("json") || type.includes("array")) {
      return "text-pink-600 bg-pink-50";
    }
    return "text-gray-600 bg-gray-50";
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Schema Browser</h1>
          <p className="text-gray-500 mt-1">
            Explore your database tables and columns
          </p>
        </div>
        <button
          onClick={loadSchema}
          disabled={loading || !selectedTarget}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Selectors */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Target Selector */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Database Connection
            </label>
            <select
              value={selectedTarget}
              onChange={(e) => setSelectedTarget(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900"
            >
              <option value="">Select a connection...</option>
              {targets.map((t) => (
                <option key={t.target_id} value={t.target_id}>
                  {t.name} ({t.database})
                </option>
              ))}
            </select>
          </div>

          {/* Schema Selector */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Schema
            </label>
            <select
              value={selectedSchema}
              onChange={(e) => setSelectedSchema(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900"
              disabled={!selectedTarget}
            >
              {schemas.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          {/* Search */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Search Tables
            </label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Filter tables..."
                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-gray-900"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Stats */}
      {schemaData && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <Database className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Database</p>
                <p className="font-semibold text-gray-900">
                  {schemaData.database}
                </p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                <Table className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Tables</p>
                <p className="font-semibold text-gray-900">
                  {schemaData.table_count}
                </p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                <Columns className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Total Columns</p>
                <p className="font-semibold text-gray-900">
                  {schemaData.tables.reduce(
                    (sum, t) => sum + t.columns.length,
                    0,
                  )}
                </p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                <Key className="w-5 h-5 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Total Indexes</p>
                <p className="font-semibold text-gray-900">
                  {schemaData.tables.reduce(
                    (sum, t) => sum + t.indexes.length,
                    0,
                  )}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tables List */}
      {loading ? (
        <div className="text-center py-12 text-gray-500">Loading schema...</div>
      ) : !selectedTarget ? (
        <div className="text-center py-12">
          <Database className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900">
            No connection selected
          </h3>
          <p className="text-gray-500 mt-1">
            Select a database connection to browse its schema
          </p>
        </div>
      ) : filteredTables.length === 0 ? (
        <div className="text-center py-12 text-gray-500">No tables found</div>
      ) : (
        <div className="space-y-2">
          {filteredTables.map((table) => (
            <div
              key={table.name}
              className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden"
            >
              {/* Table Header */}
              <button
                onClick={() => toggleTable(table.name)}
                className="w-full px-4 py-3 flex items-center justify-between hover:bg-gray-50"
              >
                <div className="flex items-center gap-3">
                  {expandedTables.has(table.name) ? (
                    <ChevronDown className="w-5 h-5 text-gray-400" />
                  ) : (
                    <ChevronRight className="w-5 h-5 text-gray-400" />
                  )}
                  <Table className="w-5 h-5 text-blue-500" />
                  <span className="font-medium text-gray-900">
                    {table.name}
                  </span>
                  <span
                    className={`text-xs px-2 py-0.5 rounded ${
                      table.type === "BASE TABLE"
                        ? "bg-blue-100 text-blue-700"
                        : "bg-purple-100 text-purple-700"
                    }`}
                  >
                    {table.type === "BASE TABLE" ? "Table" : "View"}
                  </span>
                </div>
                <div className="flex items-center gap-4 text-sm text-gray-500">
                  <span>{table.column_count} columns</span>
                  <span>{table.indexes.length} indexes</span>
                </div>
              </button>

              {/* Table Details */}
              {expandedTables.has(table.name) && (
                <div className="border-t border-gray-200">
                  {/* Columns */}
                  <div className="p-4">
                    <h4 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                      <Columns className="w-4 h-4" />
                      Columns
                    </h4>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="bg-gray-50">
                            <th className="px-3 py-2 text-left text-gray-500 font-medium">
                              Name
                            </th>
                            <th className="px-3 py-2 text-left text-gray-500 font-medium">
                              Type
                            </th>
                            <th className="px-3 py-2 text-left text-gray-500 font-medium">
                              Nullable
                            </th>
                            <th className="px-3 py-2 text-left text-gray-500 font-medium">
                              Default
                            </th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                          {table.columns.map((col) => (
                            <tr key={col.name} className="hover:bg-gray-50">
                              <td className="px-3 py-2 font-medium text-gray-900">
                                {col.name}
                              </td>
                              <td className="px-3 py-2">
                                <span
                                  className={`px-2 py-0.5 rounded text-xs font-mono ${getTypeColor(col.type)}`}
                                >
                                  {col.type}
                                </span>
                              </td>
                              <td className="px-3 py-2">
                                {col.nullable ? (
                                  <span className="text-gray-400">NULL</span>
                                ) : (
                                  <span className="text-red-500 font-medium">
                                    NOT NULL
                                  </span>
                                )}
                              </td>
                              <td className="px-3 py-2 text-gray-500 font-mono text-xs">
                                {col.default || "-"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Indexes */}
                  {table.indexes.length > 0 && (
                    <div className="p-4 border-t border-gray-200 bg-gray-50">
                      <h4 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                        <Key className="w-4 h-4" />
                        Indexes
                      </h4>
                      <div className="space-y-2">
                        {table.indexes.map((idx) => (
                          <div
                            key={idx.name}
                            className="flex items-center gap-2 text-sm"
                          >
                            {idx.is_primary ? (
                              <span className="px-2 py-0.5 rounded bg-yellow-100 text-yellow-700 text-xs font-medium">
                                PK
                              </span>
                            ) : idx.is_unique ? (
                              <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-700 text-xs font-medium">
                                UQ
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded bg-gray-100 text-gray-700 text-xs font-medium">
                                IX
                              </span>
                            )}
                            <span className="font-medium text-gray-900">
                              {idx.name}
                            </span>
                            <span className="text-gray-500">
                              ({idx.columns.join(", ")})
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
