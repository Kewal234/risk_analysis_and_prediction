import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { AlertCircle, Activity, Bell, ChevronDown, Gauge, ListChecks, Radar, Search, ShieldAlert, TrendingUp, Zap } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? '/api' : `${window.location.protocol}//${window.location.hostname}:8001`);

const scenarioPresets = [
  { label: 'Minor', magnitude: '3.4', depth: '18', latitude: '34.5', longitude: '-118.5' },
  { label: 'Moderate', magnitude: '5.2', depth: '25', latitude: '34.5', longitude: '-118.5' },
  { label: 'Severe', magnitude: '6.7', depth: '12', latitude: '34.5', longitude: '-118.5' }
];

const riskStyles = {
  HIGH: {
    text: 'text-red-400',
    badge: 'bg-red-900 text-red-300',
    panel: 'border-red-500 bg-red-950 text-red-100',
    bar: 'bg-red-500'
  },
  MEDIUM: {
    text: 'text-yellow-400',
    badge: 'bg-yellow-900 text-yellow-300',
    panel: 'border-yellow-600 bg-yellow-950 text-yellow-100',
    bar: 'bg-yellow-500'
  },
  LOW: {
    text: 'text-green-400',
    badge: 'bg-green-900 text-green-300',
    panel: 'border-green-700 bg-green-950 text-green-100',
    bar: 'bg-green-500'
  },
  ERROR: {
    text: 'text-slate-400',
    badge: 'bg-slate-700 text-slate-300',
    panel: 'border-slate-700 bg-slate-900 text-slate-200',
    bar: 'bg-slate-500'
  }
};

const getRiskStyle = (riskLevel) => riskStyles[riskLevel] || riskStyles.LOW;

const normalizePrediction = (data) => ({
  risk_level: String(data?.risk_level || 'ERROR').toUpperCase(),
  confidence: Number.isFinite(Number(data?.confidence)) ? Number(data.confidence) : 0,
  alert: data?.alert || 'Unable to classify risk.'
});

const safetyInstructions = {
  LOW: 'Stay informed and monitor updates.',
  MEDIUM: 'Avoid crowded indoor areas.',
  HIGH: 'Move to open area and follow emergency instructions.',
  ERROR: 'Check backend connection and try again.'
};

const getAlertStatus = (riskLevel) => {
  if (riskLevel === 'HIGH') return 'Emergency Alert';
  if (riskLevel === 'MEDIUM') return 'Caution Alert';
  if (riskLevel === 'LOW') return 'Normal Monitoring';
  return 'Unavailable';
};

const buildAnalysisNotes = ({ magnitude, depth }, riskLevel) => {
  if (riskLevel === 'ERROR') {
    return ['Backend connection failed.', 'Risk classification could not be completed.'];
  }

  const mag = Number(magnitude);
  const dep = Number(depth);
  const notes = [];

  if (mag >= 6) notes.push('High magnitude detected.');
  else if (mag >= 4.5) notes.push('Moderate magnitude detected.');
  else notes.push('Low magnitude detected.');

  if (dep <= 20) notes.push('Shallow depth increased impact risk.');
  else if (dep <= 70) notes.push('Moderate depth considered in classification.');
  else notes.push('Deep event reduced immediate surface risk.');

  return notes;
};

export default function EarthquakeDashboard() {
  const [earthquakes, setEarthquakes] = useState([]);
  const [highRiskCount, setHighRiskCount] = useState(0);
  const [stats, setStats] = useState(null);
  const [regionAnalytics, setRegionAnalytics] = useState([]);
  const [regionSort, setRegionSort] = useState('risk');
  const [expandedRegion, setExpandedRegion] = useState(null);
  const [regionSearch, setRegionSearch] = useState('');
  const [regionSearchResult, setRegionSearchResult] = useState(null);
  const [regionSearchError, setRegionSearchError] = useState('');
  const [regionSearching, setRegionSearching] = useState(false);
  const [loading, setLoading] = useState(true);
  const [predictionForm, setPredictionForm] = useState({
    magnitude: '5.2',
    depth: '25',
    latitude: '34.5',
    longitude: '-118.5'
  });
  const [predictionResult, setPredictionResult] = useState(null);
  const [analysisNotes, setAnalysisNotes] = useState([]);
  const [alertFeed, setAlertFeed] = useState([]);
  const [analysisEvents, setAnalysisEvents] = useState([]);
  const [showHighRiskPopup, setShowHighRiskPopup] = useState(false);
  const [predicting, setPredicting] = useState(false);

  // Fetch earthquakes
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        
        // Fetch earthquakes
        const eqRes = await axios.get(`${API_BASE_URL}/earthquakes?limit=100`);
        setEarthquakes(Array.isArray(eqRes.data) ? eqRes.data : []);

        // Fetch high-risk earthquakes
        const hrRes = await axios.get(`${API_BASE_URL}/high-risk`);
        setHighRiskCount(Array.isArray(hrRes.data) ? hrRes.data.length : 0);

        // Fetch statistics
        const statsRes = await axios.get(`${API_BASE_URL}/statistics`);
        setStats(statsRes.data);

        // Fetch region-wise seismic risk analysis from the historical dataset
        const regionRes = await axios.get(`${API_BASE_URL}/region-analytics?sort_by=${regionSort}&limit=12`);
        setRegionAnalytics(Array.isArray(regionRes.data) ? regionRes.data : []);

        setLoading(false);
      } catch (error) {
        console.error('Error fetching dashboard data:', error);
        setLoading(false);
      }
    };

    fetchData();
    // Refresh every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [regionSort]);

  // Prepare chart data
  const storedChartData = earthquakes.slice(0, 18).reverse().map((eq, idx) => ({
    time: `E${idx + 1}`,
    magnitude: Number(eq.magnitude) || 0
  }));
  const chartData = [...storedChartData, ...analysisEvents].slice(-20);
  const activeRiskStyle = getRiskStyle(predictionResult?.risk_level);
  const currentRiskLevel = predictionResult?.risk_level || 'LOW';
  const alertStatus = predictionResult ? getAlertStatus(predictionResult.risk_level) : 'Awaiting Analysis';
  const safetyRecommendation = predictionResult
    ? safetyInstructions[predictionResult.risk_level] || safetyInstructions.LOW
    : 'Run an analysis to view safety instructions.';
  const regionSearchRiskStyle = getRiskStyle(regionSearchResult?.risk_trend);

  const handlePredictionChange = (field, value) => {
    setPredictionForm((current) => ({ ...current, [field]: value }));
  };

  const applyPreset = (preset) => {
    setPredictionForm({
      magnitude: preset.magnitude,
      depth: preset.depth,
      latitude: preset.latitude,
      longitude: preset.longitude
    });
    setPredictionResult(null);
    setAnalysisNotes([]);
    setShowHighRiskPopup(false);
  };

  const predictRisk = async (event) => {
    event.preventDefault();
    setPredicting(true);
    setPredictionResult(null);
    setAnalysisNotes([]);
    setShowHighRiskPopup(false);

    const requestData = {
      magnitude: Number(predictionForm.magnitude),
      depth: Number(predictionForm.depth),
      latitude: Number(predictionForm.latitude),
      longitude: Number(predictionForm.longitude)
    };

    try {
      const response = await axios.post(`${API_BASE_URL}/predict`, requestData);
      const prediction = normalizePrediction(response.data);

      if (import.meta.env.DEV) {
        console.debug('RapidQuake /predict request:', requestData);
        console.debug('RapidQuake /predict response:', prediction);
      }

      setPredictionResult(prediction);
      setAnalysisNotes(buildAnalysisNotes(requestData, prediction.risk_level));
      setAnalysisEvents((current) => [
        ...current,
        {
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          magnitude: requestData.magnitude
        }
      ].slice(-5));
      setAlertFeed((current) => [
        {
          id: Date.now(),
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          riskLevel: prediction.risk_level,
          alert: prediction.alert
        },
        ...current
      ].slice(0, 5));
      setShowHighRiskPopup(prediction.risk_level === 'HIGH');
    } catch (error) {
      console.error('Error predicting risk:', error);
      const errorResult = {
        risk_level: 'ERROR',
        confidence: 0,
        alert: 'Unable to classify risk.'
      };
      setPredictionResult(errorResult);
      setAnalysisNotes(buildAnalysisNotes(requestData, errorResult.risk_level));
    } finally {
      setPredicting(false);
    }
  };

  const analyzeRegionSearch = async (event) => {
    event.preventDefault();
    const query = regionSearch.trim();
    if (!query) {
      setRegionSearchError('Enter a region name to analyze.');
      setRegionSearchResult(null);
      return;
    }

    setRegionSearching(true);
    setRegionSearchError('');
    setRegionSearchResult(null);

    try {
      const response = await axios.get(`${API_BASE_URL}/region-analysis?region=${encodeURIComponent(query)}`);
      setRegionSearchResult(response.data);
    } catch (error) {
      console.error('Error searching region:', error);
      setRegionSearchError(`No historical dataset records found for "${query}". Try Japan, California, Indonesia, or Alaska.`);
    } finally {
      setRegionSearching(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      {showHighRiskPopup && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-60 px-4 emergency-fade">
          <div className="w-full max-w-md rounded-lg border border-red-500 bg-red-950 p-5 text-red-50 shadow-2xl emergency-pop">
            <div className="flex items-start gap-3">
              <ShieldAlert className="mt-1 h-7 w-7 flex-none text-red-300" />
              <div className="flex-1">
                <p className="text-lg font-bold">High Risk Alert</p>
                <p className="mt-2 text-sm text-red-100">
                  Emergency precautions recommended. Move to open area and follow emergency instructions.
                </p>
                <button
                  className="mt-4 rounded bg-red-600 px-4 py-2 text-sm font-semibold text-white transition-all duration-200 hover:bg-red-500 hover:shadow-lg hover:shadow-red-950"
                  onClick={() => setShowHighRiskPopup(false)}
                  type="button"
                >
                  Acknowledge
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <header className="bg-black bg-opacity-50 backdrop-blur-md border-b border-blue-500 border-opacity-30 p-6">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Activity className="w-8 h-8 text-blue-400" />
            <div>
              <h1 className="text-3xl font-bold text-white">Earthquake AI Monitor</h1>
              <p className="text-blue-300 text-sm">Real-time seismic data + Random Forest risk classification</p>
            </div>
          </div>
          <div className="text-right text-slate-400 text-sm">
            {loading ? 'Loading...' : 'Live'}
          </div>
        </div>
      </header>

      {/* KPI Cards */}
      <section className="max-w-7xl mx-auto p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {/* Total Earthquakes */}
          <div className="bg-gradient-to-br from-blue-900 to-blue-800 rounded-lg p-6 border border-blue-500 border-opacity-30">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-blue-300 text-sm font-semibold">Total Events</p>
                <p className="text-4xl font-bold text-white mt-2">{stats?.total_earthquakes || 0}</p>
              </div>
              <Activity className="w-12 h-12 text-blue-400 opacity-50" />
            </div>
          </div>

          {/* High Risk */}
          <div className="bg-gradient-to-br from-red-900 to-red-800 rounded-lg p-6 border border-red-500 border-opacity-30">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-red-300 text-sm font-semibold">High Risk</p>
                <p className="text-4xl font-bold text-white mt-2">{highRiskCount}</p>
              </div>
              <AlertCircle className="w-12 h-12 text-red-400 opacity-50" />
            </div>
          </div>

          {/* Avg Magnitude */}
          <div className="bg-gradient-to-br from-orange-900 to-orange-800 rounded-lg p-6 border border-orange-500 border-opacity-30">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-orange-300 text-sm font-semibold">Avg Magnitude</p>
                <p className="text-4xl font-bold text-white mt-2">
                  {stats?.average_magnitude?.toFixed(2) || '0'}
                </p>
              </div>
              <TrendingUp className="w-12 h-12 text-orange-400 opacity-50" />
            </div>
          </div>

          {/* Max Magnitude */}
          <div className="bg-gradient-to-br from-purple-900 to-purple-800 rounded-lg p-6 border border-purple-500 border-opacity-30">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-purple-300 text-sm font-semibold">Max Magnitude</p>
                <p className="text-4xl font-bold text-white mt-2">
                  {stats?.max_magnitude?.toFixed(1) || '0'}
                </p>
              </div>
              <Gauge className="w-12 h-12 text-purple-400 opacity-50" />
            </div>
          </div>
        </div>

        {/* AI Risk Analyzer */}
        <div className="rounded-lg border border-slate-700 bg-slate-800 p-6 mb-8 response-center-panel">
          {predictionResult?.risk_level === 'HIGH' && (
            <div className="mb-5 flex items-center gap-3 rounded-lg border border-red-500 bg-red-950 px-4 py-3 text-red-100 emergency-banner">
              <span className="h-3 w-3 rounded-full bg-red-400 alert-pulse" />
              <div>
                <p className="text-sm font-bold">Emergency banner active</p>
                <p className="text-xs text-red-200">High risk classification detected. Immediate safety action is recommended.</p>
              </div>
            </div>
          )}

          <div className="mb-5 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <h2 className="text-white font-bold text-xl">AI Risk Analysis & Emergency Alert</h2>
              <p className="text-slate-400 text-sm">Random Forest severity classification for recorded earthquake parameters.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              {scenarioPresets.map((preset) => (
                <button
                  key={preset.label}
                  className="interactive-control rounded border border-slate-600 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-blue-400 hover:text-blue-300"
                  onClick={() => applyPreset(preset)}
                  type="button"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-col lg:flex-row lg:items-end gap-5">
            <form onSubmit={predictRisk} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 flex-1">
              <label className="text-slate-300 text-xs font-semibold">
                Magnitude
                <input
                  className="form-field mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
                  value={predictionForm.magnitude}
                  onChange={(event) => handlePredictionChange('magnitude', event.target.value)}
                  type="number"
                  step="0.1"
                />
              </label>
              <label className="text-slate-300 text-xs font-semibold">
                Depth
                <input
                  className="form-field mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
                  value={predictionForm.depth}
                  onChange={(event) => handlePredictionChange('depth', event.target.value)}
                  type="number"
                  step="0.1"
                />
              </label>
              <label className="text-slate-300 text-xs font-semibold">
                Latitude
                <input
                  className="form-field mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
                  value={predictionForm.latitude}
                  onChange={(event) => handlePredictionChange('latitude', event.target.value)}
                  type="number"
                  step="0.0001"
                />
              </label>
              <label className="text-slate-300 text-xs font-semibold">
                Longitude
                <input
                  className="form-field mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
                  value={predictionForm.longitude}
                  onChange={(event) => handlePredictionChange('longitude', event.target.value)}
                  type="number"
                  step="0.0001"
                />
              </label>
              <button
                className="interactive-control h-10 self-end rounded bg-blue-600 px-4 font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
                disabled={predicting}
                type="submit"
              >
                {predicting ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="h-3 w-3 rounded-full border-2 border-white border-t-transparent spin-loader" />
                    Analyzing
                  </span>
                ) : 'Analyze'}
              </button>
            </form>

            <div className="min-w-56 rounded border border-slate-700 bg-slate-900 p-4 interactive-card">
              <div className="flex items-center justify-between gap-3">
                <p className="text-slate-400 text-xs font-semibold">AI Risk</p>
                <div className="flex items-center gap-2">
                  <span className={`status-dot ${predicting ? 'status-dot-scanning' : predictionResult ? `status-dot-${currentRiskLevel.toLowerCase()}` : 'status-dot-idle'}`} />
                  <Zap className={`h-4 w-4 text-blue-300 ${predicting ? 'alert-pulse' : ''}`} />
                </div>
              </div>
              <p className={`mt-1 text-3xl font-bold ${activeRiskStyle.text}`}>
                {predicting ? 'SCANNING' : predictionResult?.risk_level || '--'}
              </p>
              <p className="text-slate-400 text-xs">
                Confidence: {predictionResult ? `${predictionResult.confidence}%` : '--'}
              </p>
              <div className="mt-3 h-2 overflow-hidden rounded bg-slate-700">
                <div
                  className={`h-2 rounded ${activeRiskStyle.bar} confidence-bar`}
                  style={{ width: `${predictionResult?.confidence || 0}%` }}
                />
              </div>
            </div>
          </div>

          {predicting && (
            <div className="mt-5 rounded-lg border border-blue-500 border-opacity-40 bg-slate-950 p-4 smooth-reveal interactive-card">
              <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-blue-200">
                <Radar className="h-4 w-4" />
                AI scanning seismic parameters
              </div>
              <div className="scan-window">
                <div className="scan-line" />
                <div className="grid grid-cols-2 gap-3 text-xs text-slate-300 md:grid-cols-4">
                  <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Magnitude check</div>
                  <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Depth check</div>
                  <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Risk class</div>
                  <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Alert status</div>
                </div>
              </div>
            </div>
          )}

          {predictionResult && (
            <div className="mt-5 grid grid-cols-1 gap-4 xl:grid-cols-3 smooth-reveal">
              <div className={`rounded-lg border p-4 interactive-card ${activeRiskStyle.panel}`}>
                <div className="mb-4 flex items-center justify-between gap-3">
                  <p className="text-sm font-semibold">Risk Result Card</p>
                  <span className={`rounded px-2 py-1 text-xs font-bold ${activeRiskStyle.badge}`}>
                    {currentRiskLevel}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                    <p className="text-xs opacity-75">Risk Level</p>
                    <p className="mt-1 text-xl font-bold">{predictionResult.risk_level}</p>
                  </div>
                  <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                    <p className="text-xs opacity-75">Confidence</p>
                    <p className="mt-1 text-xl font-bold">{predictionResult.confidence}%</p>
                  </div>
                  <div className="col-span-2 rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                    <p className="text-xs opacity-75">Alert Status</p>
                    <p className="mt-1 font-semibold">{alertStatus}</p>
                    <p className="mt-2 text-sm">{predictionResult.alert}</p>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-slate-700 bg-slate-900 p-4 interactive-card">
                <div className="mb-3 flex items-center gap-2 text-slate-100">
                  <ListChecks className="h-4 w-4 text-blue-300" />
                  <p className="text-sm font-semibold">AI Analysis Explanation</p>
                </div>
                <div className="space-y-2">
                  {analysisNotes.map((note) => (
                    <div key={note} className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-300 result-metric">
                      {note}
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-lg border border-slate-700 bg-slate-900 p-4 interactive-card">
                <div className="mb-3 flex items-center gap-2 text-slate-100">
                  <ShieldAlert className="h-4 w-4 text-blue-300" />
                  <p className="text-sm font-semibold">Safety Instructions</p>
                </div>
                <p className="rounded border border-slate-700 bg-slate-950 px-3 py-3 text-sm text-slate-200 result-metric">
                  {safetyRecommendation}
                </p>
              </div>
            </div>
          )}

          <div className="mt-5 rounded-lg border border-slate-700 bg-slate-900 p-4 interactive-card">
            <div className="mb-3 flex items-center gap-2 text-slate-100">
              <Bell className="h-4 w-4 text-blue-300" />
              <p className="text-sm font-semibold">Recent Alert Activity</p>
            </div>
            {alertFeed.length === 0 ? (
              <p className="text-sm text-slate-500">No alert activity yet. Run an analysis to create the first entry.</p>
            ) : (
              <div className="space-y-2">
                {alertFeed.map((entry) => {
                  const entryStyle = getRiskStyle(entry.riskLevel);
                  return (
                    <div key={entry.id} className="alert-feed-item flex items-center justify-between gap-3 rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm">
                      <div className="flex items-center gap-2">
                        <span className={`h-2.5 w-2.5 rounded-full ${entry.riskLevel === 'HIGH' ? 'bg-red-400 alert-pulse' : entry.riskLevel === 'MEDIUM' ? 'bg-yellow-400' : 'bg-green-400'}`} />
                        <span className="text-slate-400">[{entry.time}]</span>
                        <span className={`font-bold ${entryStyle.text}`}>{entry.riskLevel} RISK ALERT</span>
                      </div>
                      <span className="hidden text-xs text-slate-500 md:inline">{entry.alert}</span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Magnitude Trend Chart */}
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700 mb-8">
          <h2 className="text-white font-bold text-xl mb-4">Magnitude Trend</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="time" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #3B82F6' }} />
              <Line type="monotone" dataKey="magnitude" stroke="#3B82F6" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Region-wise Seismic Risk Analysis */}
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700 mb-8">
          <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div>
              <h2 className="text-white font-bold text-xl">Region-wise Seismic Risk Analysis</h2>
              <p className="text-slate-400 text-sm">
                AI-based regional risk tendencies from historical earthquake_dataset.csv records.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                className={`interactive-control rounded border px-3 py-2 text-xs font-semibold ${
                  regionSort === 'risk'
                    ? 'border-blue-400 bg-blue-600 text-white'
                    : 'border-slate-600 bg-slate-900 text-slate-200 hover:border-blue-400 hover:text-blue-300'
                }`}
                onClick={() => setRegionSort('risk')}
                type="button"
              >
                Highest Risk
              </button>
              <button
                className={`interactive-control rounded border px-3 py-2 text-xs font-semibold ${
                  regionSort === 'events'
                    ? 'border-blue-400 bg-blue-600 text-white'
                    : 'border-slate-600 bg-slate-900 text-slate-200 hover:border-blue-400 hover:text-blue-300'
                }`}
                onClick={() => setRegionSort('events')}
                type="button"
              >
                Most Active Region
              </button>
            </div>
          </div>

          <div className="mb-4 rounded-lg border border-blue-500 border-opacity-30 bg-slate-950 px-4 py-3 text-sm text-slate-300">
            This section does not predict future earthquakes. It studies recorded events to estimate regional seismic risk tendencies and emergency readiness priority.
          </div>

          <form
            className="mb-5 rounded-lg border border-slate-700 bg-slate-900 p-4 interactive-card"
            onSubmit={analyzeRegionSearch}
          >
            <div className="flex flex-col gap-3 lg:flex-row lg:items-end">
              <label className="flex-1 text-xs font-semibold text-slate-300">
                Region Search & Seismic Risk Intelligence
                <div className="mt-1 flex items-center gap-2 rounded border border-slate-600 bg-slate-950 px-3 py-2 form-field">
                  <Search className="h-4 w-4 text-blue-300" />
                  <input
                    className="w-full bg-transparent text-sm text-white placeholder:text-slate-500 focus:outline-none"
                    onChange={(event) => setRegionSearch(event.target.value)}
                    placeholder="Search region (e.g. Japan, California, Indonesia)"
                    value={regionSearch}
                    type="text"
                  />
                </div>
              </label>
              <button
                className="interactive-control h-10 rounded bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
                disabled={regionSearching}
                type="submit"
              >
                {regionSearching ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="h-3 w-3 rounded-full border-2 border-white border-t-transparent spin-loader" />
                    Analyzing
                  </span>
                ) : 'Analyze Region'}
              </button>
            </div>

            {regionSearching && (
              <div className="mt-4 rounded-lg border border-blue-500 border-opacity-40 bg-slate-950 p-4 smooth-reveal">
                <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-blue-200">
                  <Radar className="h-4 w-4 alert-pulse" />
                  Searching historical records and calculating regional risk tendency
                </div>
                <div className="scan-window">
                  <div className="scan-line" />
                  <div className="grid grid-cols-2 gap-3 text-xs text-slate-300 md:grid-cols-4">
                    <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Dataset match</div>
                    <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Magnitude pattern</div>
                    <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Depth average</div>
                    <div className="rounded border border-slate-700 bg-slate-900 p-3 scanning-step">Risk trend</div>
                  </div>
                </div>
              </div>
            )}

            {regionSearchError && (
              <div className="mt-4 rounded-lg border border-slate-600 bg-slate-950 px-4 py-3 text-sm text-slate-300 smooth-reveal">
                {regionSearchError}
              </div>
            )}

            {regionSearchResult && (
              <div className="mt-4 smooth-reveal">
                {regionSearchResult.risk_trend === 'HIGH' && (
                  <div className="mb-4 flex items-start gap-3 rounded-lg border border-red-500 bg-red-950 px-4 py-3 text-red-100 emergency-banner">
                    <ShieldAlert className="mt-0.5 h-5 w-5 flex-none text-red-300" />
                    <div>
                      <p className="text-sm font-bold">High Regional Risk Tendency</p>
                      <p className="mt-1 text-xs text-red-200">
                        Review emergency contacts, evacuation routes, first-aid supplies, and local alert channels for this region.
                      </p>
                    </div>
                  </div>
                )}

                <div className={`rounded-lg border p-4 interactive-card ${regionSearchRiskStyle.panel}`}>
                  <div className="mb-4 flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                    <div>
                      <p className="text-xs font-semibold opacity-80">Searched Region</p>
                      <h3 className="text-2xl font-bold">{regionSearchResult.region}</h3>
                    </div>
                    <span className={`w-fit rounded px-3 py-1 text-xs font-bold ${regionSearchRiskStyle.badge}`}>
                      {regionSearchResult.risk_trend} RISK
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-sm lg:grid-cols-5">
                    <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                      <p className="text-xs opacity-75">Total Events</p>
                      <p className="mt-1 text-xl font-bold">{regionSearchResult.events}</p>
                    </div>
                    <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                      <p className="text-xs opacity-75">Avg Magnitude</p>
                      <p className="mt-1 text-xl font-bold">{Number(regionSearchResult.avg_magnitude).toFixed(2)}</p>
                    </div>
                    <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                      <p className="text-xs opacity-75">Max Magnitude</p>
                      <p className="mt-1 text-xl font-bold">{Number(regionSearchResult.max_magnitude).toFixed(1)}</p>
                    </div>
                    <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                      <p className="text-xs opacity-75">Avg Depth</p>
                      <p className="mt-1 text-xl font-bold">{Number(regionSearchResult.avg_depth).toFixed(1)} km</p>
                    </div>
                    <div className="rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-3 result-metric">
                      <p className="text-xs opacity-75">High-risk Events</p>
                      <p className="mt-1 text-xl font-bold">{regionSearchResult.high_risk_frequency}</p>
                    </div>
                  </div>

                  <div className="mt-4 rounded border border-white border-opacity-10 bg-black bg-opacity-20 p-4 result-metric">
                    <div className="mb-2 flex items-center gap-2">
                      <Zap className="h-4 w-4" />
                      <p className="text-sm font-semibold">AI Regional Insight</p>
                    </div>
                    <p className="text-sm leading-6">{regionSearchResult.insight}</p>
                    <p className="mt-3 text-xs opacity-75">
                      Based on historical records only. This is not a future earthquake prediction.
                    </p>
                  </div>
                </div>
              </div>
            )}
          </form>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            {regionAnalytics.map((region) => {
              const regionRiskStyle = getRiskStyle(region.risk_trend);
              const isExpanded = expandedRegion === region.region;
              return (
                <div
                  key={region.region}
                  className="interactive-card region-risk-card rounded-lg border border-slate-700 bg-slate-900 p-4"
                >
                  <button
                    className="flex w-full items-start justify-between gap-3 text-left"
                    onClick={() => setExpandedRegion(isExpanded ? null : region.region)}
                    type="button"
                  >
                    <div>
                      <p className="text-sm font-bold text-white">{region.region}</p>
                      <p className="text-xs text-slate-500">Historical regional seismic intelligence</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`rounded px-2 py-1 text-xs font-bold ${regionRiskStyle.badge}`}>
                        {region.risk_trend} RISK
                      </span>
                      <ChevronDown className={`h-4 w-4 text-slate-400 region-chevron ${isExpanded ? 'region-chevron-open' : ''}`} />
                    </div>
                  </button>

                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm lg:grid-cols-4">
                    <div className="rounded border border-slate-700 bg-slate-950 p-3 result-metric">
                      <p className="text-xs text-slate-500">Total Events</p>
                      <p className="mt-1 text-xl font-bold text-blue-300">{region.events}</p>
                    </div>
                    <div className="rounded border border-slate-700 bg-slate-950 p-3 result-metric">
                      <p className="text-xs text-slate-500">Average Magnitude</p>
                      <p className="mt-1 text-xl font-bold text-orange-300">
                        {Number(region.avg_magnitude).toFixed(2)}
                      </p>
                    </div>
                    <div className="rounded border border-slate-700 bg-slate-950 p-3 result-metric">
                      <p className="text-xs text-slate-500">Max Magnitude</p>
                      <p className="mt-1 text-xl font-bold text-red-300">
                        {Number(region.max_magnitude).toFixed(1)}
                      </p>
                    </div>
                    <div className="rounded border border-slate-700 bg-slate-950 p-3 result-metric">
                      <p className="text-xs text-slate-500">High-risk Events</p>
                      <p className="mt-1 text-xl font-bold text-yellow-300">{region.high_risk_frequency}</p>
                    </div>
                  </div>

                  <div className={`region-card-details ${isExpanded ? 'region-card-details-open' : ''}`}>
                    <div className="mt-4 rounded border border-slate-700 bg-slate-950 p-4">
                      <div className="mb-2 flex items-center gap-2">
                        <Zap className="h-4 w-4 text-blue-300" />
                        <p className="text-sm font-semibold text-white">AI Regional Insight</p>
                      </div>
                      <p className="text-sm leading-6 text-slate-300">{region.insight}</p>
                      <div className="mt-3 h-2 overflow-hidden rounded bg-slate-800">
                        <div
                          className={`h-2 rounded ${regionRiskStyle.bar} confidence-bar`}
                          style={{
                            width: `${region.risk_trend === 'HIGH' ? 92 : region.risk_trend === 'MEDIUM' ? 62 : 32}%`
                          }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Earthquakes Table */}
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <h2 className="text-white font-bold text-xl mb-4">Latest Earthquakes</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-700">
                  <th className="text-left p-3 text-slate-300">Location</th>
                  <th className="text-left p-3 text-slate-300">Magnitude</th>
                  <th className="text-left p-3 text-slate-300">Depth (km)</th>
                  <th className="text-left p-3 text-slate-300">Risk</th>
                  <th className="text-left p-3 text-slate-300">Time</th>
                </tr>
              </thead>
              <tbody>
                {earthquakes.slice(0, 10).map((eq, idx) => (
                  <tr key={idx} className="border-b border-slate-700 hover:bg-slate-700 hover:bg-opacity-50">
                    <td className="p-3 text-white">{eq.location}</td>
                    <td className="p-3">
                      <span className={`font-bold ${eq.magnitude > 5.5 ? 'text-red-400' : 'text-yellow-400'}`}>
                        {eq.magnitude.toFixed(1)}
                      </span>
                    </td>
                    <td className="p-3 text-slate-300">{eq.depth.toFixed(1)}</td>
                    <td className="p-3">
                      <span className={`px-2 py-1 rounded text-xs font-semibold ${
                        eq.ai_risk_level === 'HIGH' ? 'bg-red-900 text-red-300' :
                        eq.ai_risk_level === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300' :
                        'bg-green-900 text-green-300'
                      }`}>
                        {eq.ai_risk_level || 'UNKNOWN'}
                      </span>
                    </td>
                    <td className="p-3 text-slate-400 text-xs">
                      {new Date(eq.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-700 bg-black bg-opacity-30 mt-12 p-6 text-center text-slate-400">
        <p>Earthquake AI System v1.0 | Real-time data from USGS | Random Forest risk classification</p>
        <p className="text-xs mt-2">Last updated: {new Date().toLocaleString()}</p>
      </footer>
    </div>
  );
}
