import { useCallback, useEffect, useState } from "react";
import apiClient from "../api/apiClient";
import AiReportModal from "../components/AiReportModal";
import AnomalyAlerts from "../components/AnomalyAlerts";
import KpiCards from "../components/KpiCards";
import Navbar from "../components/Navbar";
import RecordExplorer from "../components/RecordExplorer";
import SentimentPanel from "../components/SentimentPanel";
import TrendAnomalyChart from "../components/TrendAnomalyChart";

export default function Dashboard() {
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [selectedSentiment, setSelectedSentiment] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [page, setPage] = useState(1);

  const [overview, setOverview] = useState(null);
  const [trends, setTrends] = useState([]);
  const [sentimentData, setSentimentData] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [recordsData, setRecordsData] = useState(null);

  const [loadingAnalytics, setLoadingAnalytics] = useState(true);
  const [loadingRecords, setLoadingRecords] = useState(true);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [pipelineBanner, setPipelineBanner] = useState("");

  const [activeReport, setActiveReport] = useState(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);

  // Debounce search query
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchQuery);
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const loadAnalytics = useCallback(async (category) => {
    setLoadingAnalytics(true);
    try {
      const [ov, tr, se, an] = await Promise.all([
        apiClient.getOverview(),
        apiClient.getTrends(category, 60),
        apiClient.getSentiment(category),
        apiClient.getAnomalies(category, 15),
      ]);
      setOverview(ov);
      setTrends(tr.series || []);
      setSentimentData(se);
      setAnomalies(an.alerts || []);
    } catch (err) {
      console.error("Failed to load analytics:", err);
    } finally {
      setLoadingAnalytics(false);
    }
  }, []);

  const loadRecords = useCallback(async (params) => {
    setLoadingRecords(true);
    try {
      const data = await apiClient.getRecords(params);
      setRecordsData(data);
    } catch (err) {
      console.error("Failed to load records:", err);
    } finally {
      setLoadingRecords(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics(selectedCategory);
  }, [selectedCategory, loadAnalytics]);

  useEffect(() => {
    loadRecords({
      page,
      pageSize: 12,
      search: debouncedSearch,
      category: selectedCategory,
      sentiment: selectedSentiment,
    });
  }, [page, debouncedSearch, selectedCategory, selectedSentiment, loadRecords]);

  const handleCategoryChange = (cat) => {
    setSelectedCategory(cat);
    setPage(1);
  };

  const handleSentimentChange = (sent) => {
    setSelectedSentiment(sent);
    setPage(1);
  };

  const handleRunPipeline = async () => {
    setRunningPipeline(true);
    try {
      const res = await apiClient.runPipeline();
      setPipelineBanner(
        `${res.message} Total indexed records: ${res.total_records.toLocaleString()}.`
      );
      await Promise.all([
        loadAnalytics(selectedCategory),
        loadRecords({
          page: 1,
          pageSize: 12,
          search: debouncedSearch,
          category: selectedCategory,
          sentiment: selectedSentiment,
        }),
      ]);
      setPage(1);
    } catch (err) {
      setPipelineBanner("Live extraction encountered an error. Check backend connectivity.");
      console.error("Pipeline error:", err);
    } finally {
      setRunningPipeline(false);
    }
  };

  const handleGenerateReport = async () => {
    setGeneratingReport(true);
    try {
      const report = await apiClient.generateReport({
        category: selectedCategory,
      });
      setActiveReport(report);
      setReportModalOpen(true);
    } catch (err) {
      setPipelineBanner("Unable to generate AI executive report. Check backend API status.");
      console.error("Report generation error:", err);
    } finally {
      setGeneratingReport(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B1120] text-slate-100">
      <Navbar
        overview={overview}
        runningPipeline={runningPipeline}
        generatingReport={generatingReport}
        pipelineBanner={pipelineBanner}
        onRunPipeline={handleRunPipeline}
        onGenerateReport={handleGenerateReport}
        onDismissBanner={() => setPipelineBanner("")}
      />

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        {/* Top KPI Cards */}
        <KpiCards overview={overview} loading={loadingAnalytics && !overview} />

        {/* Trend/Anomaly Chart + Anomaly Alerts Feed */}
        <section className="grid grid-cols-1 gap-6 xl:grid-cols-3">
          <div className="xl:col-span-2">
            <TrendAnomalyChart
              series={trends}
              selectedCategory={selectedCategory}
              onCategoryChange={handleCategoryChange}
              loading={loadingAnalytics}
            />
          </div>
          <div className="xl:col-span-1">
            <AnomalyAlerts alerts={anomalies} loading={loadingAnalytics} />
          </div>
        </section>

        {/* Sentiment Distribution + Emerging Topic Velocity */}
        <SentimentPanel sentimentData={sentimentData} loading={loadingAnalytics} />

        {/* Searchable, Paginated Record Explorer */}
        <RecordExplorer
          recordsData={recordsData}
          loading={loadingRecords}
          searchQuery={searchQuery}
          selectedSentiment={selectedSentiment}
          selectedCategory={selectedCategory}
          page={page}
          onSearchChange={setSearchQuery}
          onSentimentChange={handleSentimentChange}
          onPageChange={setPage}
        />
      </main>

      <AiReportModal
        report={activeReport}
        isOpen={reportModalOpen}
        onClose={() => setReportModalOpen(false)}
      />
    </div>
  );
}
