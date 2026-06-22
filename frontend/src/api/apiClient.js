import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const apiClient = {
  async getHealth() {
    const { data } = await client.get("/api/health");
    return data;
  },

  async getOverview() {
    const { data } = await client.get("/api/analytics/overview");
    return data;
  },

  async getTrends(category = "All", days = 60) {
    const { data } = await client.get("/api/analytics/trends", {
      params: { category, days },
    });
    return data;
  },

  async getSentiment(category = "All") {
    const { data } = await client.get("/api/analytics/sentiment", {
      params: { category },
    });
    return data;
  },

  async getAnomalies(category = "All", limit = 15) {
    const { data } = await client.get("/api/analytics/anomalies", {
      params: { category, limit },
    });
    return data;
  },

  async getRecords({ page = 1, pageSize = 12, search = "", category = "All", sentiment = "All" } = {}) {
    const { data } = await client.get("/api/records", {
      params: {
        page,
        page_size: pageSize,
        search,
        category,
        sentiment,
      },
    });
    return data;
  },

  async runPipeline() {
    const { data } = await client.post("/api/pipeline/run");
    return data;
  },

  async generateReport({ category = "All", focus = null } = {}) {
    const { data } = await client.post("/api/reports/generate", {
      category,
      focus,
    });
    return data;
  },

  async getReportHistory(limit = 10) {
    const { data } = await client.get("/api/reports/history", {
      params: { limit },
    });
    return data;
  },
};

export default apiClient;
