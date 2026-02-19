'use client';

import { useState, useEffect } from 'react';
import axios from 'axios';
import Link from 'next/link';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip } from 'recharts';
import TrustMeter from '../components/TrustMeter';
import QualityDashboard from '../components/QualityDashboard';
import './globals.css';

const API_BASE = 'http://127.0.0.1:8000/api/v1';
const AUTH_API = 'http://127.0.0.1:8000';

const COLORS = {
  positive: '#22C55E',
  neutral: '#9CA3AF',
  negative: '#EF4444'
};

// --- Helper Components ---

const Tooltip = ({ content, children }: { content: string; children: React.ReactNode }) => (
  <div className="group relative inline-block">
    {children}
    <div className="invisible group-hover:visible opacity-0 group-hover:opacity-100 transition-opacity absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-3 py-1.5 bg-zinc-800 text-white text-xs rounded-lg border border-zinc-700 whitespace-nowrap z-50 shadow-xl">
      {content}
      <div className="absolute top-full left-1/2 transform -translate-x-1/2 -mt-1 border-4 border-transparent border-t-zinc-800"></div>
    </div>
  </div>
);

const MetricCard = ({ title, icon, children, glowColor = 'blue', tooltip }: any) => {
  const colorStyles: any = {
    blue: {
      borderT: 'border-t-zinc-500',
      iconBg: 'bg-zinc-500/10',
      iconText: 'text-zinc-200'
    },
    purple: {
      borderT: 'border-t-zinc-400',
      iconBg: 'bg-zinc-400/10',
      iconText: 'text-zinc-200'
    },
    red: {
      borderT: 'border-t-zinc-200',
      iconBg: 'bg-zinc-200/10',
      iconText: 'text-zinc-100'
    }
  };

  const styles = colorStyles[glowColor] || colorStyles.blue;

  return (
    <div className={`card p-5 h-full border-t-4 ${styles.borderT} hover:shadow-[0_0_20px_rgba(255,255,255,0.05)] transition-all`}>
      <div className="flex items-center gap-2 mb-4">
        <div className={`p-2 rounded-lg ${styles.iconBg} ${styles.iconText}`}>
          {icon}
        </div>
        <h3 className="text-sm font-bold text-gray-200 uppercase tracking-wider flex items-center gap-2">
          {title}
          {tooltip && (
            <Tooltip content={tooltip}>
              <svg className="w-4 h-4 text-gray-500 hover:text-gray-300 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </Tooltip>
          )}
        </h3>
      </div>
      {children}
    </div>
  );
};

const ScoreBar = ({ label, score, color, invert = false }: any) => {
  const safeScore = typeof score === 'number' ? score : 0;
  // For 'invert', lower score is better (e.g. Toxicity)
  let colorClass = 'bg-zinc-500';

  if (color) {
    colorClass = color;
  } else if (invert) {
    // Invert: High score = Red (Bad), Low score = Green (Good)
    colorClass = safeScore < 30 ? 'bg-green-500' : safeScore < 70 ? 'bg-orange-500' : 'bg-red-500';
  } else {
    // Normal: High score = Red (Bad/High Risk), Low score = Green (Good/Stable)
    // Wait, usually ScoreBar implies "Strength".
    // For Escalation/Velocity: High = Alert (Red/Orange).
    colorClass = safeScore >= 70 ? 'bg-red-500' : safeScore >= 40 ? 'bg-orange-500' : 'bg-green-500';
  }

  // Override logic for specific named bars if needed, but generic usage above covers most.
  // Explicitly passed 'color' prop overrides this.

  return (
    <div className="mb-3 last:mb-0">
      <div className="flex justify-between text-xs mb-1">
        <span className="text-gray-400 font-medium">{label}</span>
        <span className="text-gray-200 font-bold">{safeScore.toFixed(0)}/100</span>
      </div>
      <div className="h-2 bg-zinc-700/50 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-1000 ${colorClass}`}
          style={{ width: `${safeScore}%` }}
        ></div>
      </div>
    </div>
  );
};

export default function Home() {
  const [articles, setArticles] = useState<any[]>([]);
  const [selectedArticle, setSelectedArticle] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [escalation, setEscalation] = useState<any>(null);
  const [trust, setTrust] = useState<any>(null);
  const [quality, setQuality] = useState<any>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [user, setUser] = useState<any>(null);

  // URL Scraping State
  const [articleUrl, setArticleUrl] = useState('');
  const [scraping, setScraping] = useState(false);
  const [scrapeResult, setScrapeResult] = useState<any>(null);

  useEffect(() => {
    checkUser();
    loadArticles();
  }, []);

  const checkUser = async () => {
    const token = localStorage.getItem('token');
    if (token) {
      try {
        const response = await axios.get(`${AUTH_API}/users/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setUser(response.data);
      } catch (error) {
        console.error('Auth check failed:', error);
        localStorage.removeItem('token'); // Invalid token
      }
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
  };

  const handleUrlScrape = async () => {
    if (!articleUrl.trim()) return;

    setScraping(true);
    setScrapeResult(null);

    try {
      const response = await axios.post(`${API_BASE}/articles/scrape`, {
        url: articleUrl
      });
      setScrapeResult({ status: 'success', ...response.data });
      setArticleUrl(''); // Clear input
      await loadArticles(); // Refresh article list

      // Auto-select the new article
      if (response.data.article_id) {
        await loadAllAnalytics(response.data.article_id);
      }
    } catch (error: any) {
      setScrapeResult({
        status: 'error',
        message: error.response?.data?.detail || 'Failed to scrape article. Comments might not be public.'
      });
    } finally {
      setScraping(false);
    }
  };

  const loadArticles = async () => {
    try {
      const response = await axios.get(`${API_BASE}/articles`);
      setArticles(response.data.articles);
    } catch (error) {
      console.error('Failed to load articles:', error);
    }
  };

  const loadAllAnalytics = async (articleId: string) => {
    setLoading(true);
    try {
      const [analyticsRes, escalationRes, trustRes, qualityRes] = await Promise.all([
        axios.get(`${API_BASE}/articles/${articleId}/analytics`),
        axios.get(`${API_BASE}/articles/${articleId}/escalation`),
        axios.get(`${API_BASE}/articles/${articleId}/trust`),
        axios.get(`${API_BASE}/articles/${articleId}/quality`)
      ]);

      setAnalytics(analyticsRes.data);
      setSelectedArticle(analyticsRes.data.article);
      setEscalation(escalationRes.data);
      setTrust(trustRes.data);
      setQuality(qualityRes.data);
    } catch (error) {
      console.error('Failed to load analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadResult(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_BASE}/comments/batch`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setUploadResult({ status: 'success', ...response.data });
      await loadArticles();
    } catch (error: any) {
      setUploadResult({
        status: 'error',
        message: error.response?.data?.detail || 'Upload failed'
      });
    } finally {
      setUploading(false);
    }
  };

  const getRiskBadgeColor = (riskLevel: string) => {
    switch (riskLevel?.toLowerCase()) {
      case 'high_risk':
        return 'badge-danger';
      case 'escalating':
        return 'badge-warning';
      default:
        return 'badge-success';
    }
  };

  const getRiskLabel = (riskLevel: string) => {
    switch (riskLevel?.toLowerCase()) {
      case 'high_risk':
        return 'High Risk';
      case 'escalating':
        return 'Escalating';
      default:
        return 'Stable';
    }
  };

  return (
    <div className="min-h-screen bg-[#09090b] text-gray-100 font-sans selection:bg-white/20">
      {/* Top Navigation Bar */}
      <nav className="bg-zinc-900/80 backdrop-blur-md border-b border-zinc-800 sticky top-0 z-50 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-zinc-900 rounded-xl flex items-center justify-center shadow-lg shadow-black/50 border border-zinc-800">
                <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  {/* Newspaper */}
                  <path d="M19 4H5C3.89543 4 3 4.89543 3 6V20C3 21.1046 3.89543 22 5 22H19C20.1046 22 21 21.1046 21 20V6C21 4.89543 20.1046 4 19 4Z" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                  <path d="M7 8H17" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
                  <path d="M7 12H13" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
                  <path d="M7 16H11" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
                  {/* Neural Network / Brain (Right Side) */}
                  <circle cx="17" cy="12" r="1" fill="#A1A1AA" />
                  <circle cx="17" cy="16" r="1" fill="#A1A1AA" />
                  <circle cx="20" cy="14" r="1" fill="#A1A1AA" />
                  <path d="M17 12L20 14L17 16" stroke="#A1A1AA" strokeWidth="0.5" />
                  {/* Magnifying Glass */}
                  <path d="M14.5 14.5L16.5 16.5" stroke="#FBBF24" strokeWidth="2" strokeLinecap="round" />
                  <circle cx="11" cy="11" r="4" stroke="#FBBF24" strokeWidth="1.5" />
                </svg>
              </div>
              <div>
                <h1 className="text-lg font-bold text-white">NewsAnalyzer.AI</h1>
                <p className="text-[10px] text-gray-400 font-medium tracking-widest uppercase">Intelligent Comment Analytics</p>
              </div>
            </div>

            <div className="hidden md:flex items-center gap-4">
              {user ? (
                <div className="flex items-center gap-3">
                  <span className="text-xs text-gray-400">
                    {user.email}
                  </span>
                  <button
                    onClick={handleLogout}
                    className="text-xs font-semibold text-white bg-zinc-800 hover:bg-zinc-700 px-3 py-1.5 rounded-lg border border-zinc-700 transition-colors"
                  >
                    Sign Out
                  </button>
                </div>
              ) : (
                <Link href="/login" className="text-xs font-semibold text-black bg-white hover:bg-gray-200 px-4 py-2 rounded-lg transition-colors">
                  Sign In
                </Link>
              )}
              <div className="px-3 py-1.5 rounded-lg bg-zinc-800/50 border border-zinc-700 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                <span className="text-xs font-medium text-gray-300">System Active</span>
              </div>
            </div>
          </div>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="grid grid-cols-12 gap-8">
          {/* Sidebar - Control Panel */}
          <div className="col-span-12 lg:col-span-3 space-y-6">

            {/* Action Card */}
            <div className="card p-5 sticky top-24">
              <h2 className="text-sm font-bold text-gray-200 mb-5 flex items-center gap-2 uppercase tracking-wider">
                <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Control Panel
              </h2>

              {/* URL Scraping Input */}
              <div className="mb-6">
                <label className="text-xs text-gray-400 font-semibold mb-2 block ml-1">Analyze Article URL</label>
                <div className="relative mb-2">
                  <input
                    type="url"
                    value={articleUrl}
                    onChange={(e) => setArticleUrl(e.target.value)}
                    placeholder="https://example.com/article..."
                    className="w-full bg-zinc-900/50 border border-zinc-700/50 rounded-lg text-xs py-2.5 pl-3 pr-8 focus:border-white/50 focus:ring-1 focus:ring-white/50 outline-none transition-all placeholder:text-zinc-600 text-gray-200"
                    disabled={scraping}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        handleUrlScrape();
                      }
                    }}
                  />
                  {articleUrl && !scraping && (
                    <button
                      onClick={() => setArticleUrl('')}
                      className="absolute right-2 top-2.5 text-gray-500 hover:text-gray-300 transition-colors"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                    </button>
                  )}
                </div>

                <button
                  onClick={handleUrlScrape}
                  disabled={!articleUrl.trim() || scraping}
                  className="w-full btn-primary text-xs py-2.5 flex items-center justify-center gap-2 group disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  {scraping ? (
                    <>
                      <div className="w-3 h-3 border-2 border-black/30 border-t-black rounded-full animate-spin"></div>
                      <span className="text-black/90">Analyzing...</span>
                    </>
                  ) : (
                    <>
                      <span className="font-semibold">Run Analysis</span>
                      <svg className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                    </>
                  )}
                </button>
              </div>

              {/* User Guidance Steps */}
              <div className="mt-4 px-2 py-3 bg-zinc-800/50 rounded-lg border border-zinc-700/30">
                <div className="space-y-3">
                  <div className="flex items-center gap-3 text-xs text-gray-400">
                    <span className="w-5 h-5 rounded-full bg-zinc-700 flex items-center justify-center text-[10px] font-bold text-gray-300 shadow-sm">1</span>
                    <span>Paste news article URL</span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-gray-400">
                    <span className="w-5 h-5 rounded-full bg-zinc-700 flex items-center justify-center text-[10px] font-bold text-gray-300 shadow-sm">2</span>
                    <span>Click <b>Run Analysis</b></span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-gray-400">
                    <span className="w-5 h-5 rounded-full bg-zinc-700 flex items-center justify-center text-[10px] font-bold text-gray-300 shadow-sm">3</span>
                    <span>View real-time insights</span>
                  </div>
                </div>
              </div>

              {/* Scrape Result Feedback */}
              {scrapeResult && (
                <div className={`mt-4 p-3 rounded-lg border backdrop-blur-sm animate-fade-in ${scrapeResult.status === 'success' ? 'bg-green-500/10 border-green-500/20' : 'bg-red-500/10 border-red-500/20'
                  }`}>
                  {scrapeResult.status === 'success' ? (
                    <div className="flex gap-2">
                      <div className="bg-green-500/20 p-1.5 rounded-full h-fit">
                        <svg className="w-3.5 h-3.5 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                      </div>
                      <div>
                        <p className="text-xs font-bold text-green-400">Analysis Complete</p>
                        <p className="text-[10px] text-green-300/70 mt-0.5">Found {scrapeResult.total_comments} comments</p>
                      </div>
                    </div>
                  ) : (
                    <div className="flex gap-2">
                      <div className="bg-red-500/20 p-1.5 rounded-full h-fit">
                        <svg className="w-3.5 h-3.5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                      </div>
                      <div>
                        <p className="text-xs font-bold text-red-400">Analysis Failed</p>
                        <p className="text-[10px] text-red-300/70 mt-0.5 leading-tight">{scrapeResult.message}</p>
                        <div className="mt-2 text-[10px] text-red-300/50 flex flex-col gap-1">
                          <span>• Check if URL is correct</span>
                          <span>• Ensure site is public</span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Upload Divider */}
            <div className="relative flex py-2 items-center mb-6">
              <div className="flex-grow border-t border-zinc-700"></div>
              <span className="flex-shrink-0 mx-4 text-[10px] text-gray-500 font-semibold uppercase tracking-wider">OR</span>
              <div className="flex-grow border-t border-zinc-700"></div>
            </div>

            {/* CSV Upload */}
            <label className="group block relative cursor-pointer">
              <div className="border-2 border-dashed border-gray-700 rounded-xl p-4 text-center hover:border-white/50 hover:bg-zinc-800/80 transition-all">
                <div className="w-10 h-10 mx-auto bg-zinc-800 rounded-full flex items-center justify-center mb-2 group-hover:scale-110 transition-transform shadow-md">
                  {uploading ? (
                    <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  ) : (
                    <svg className="w-5 h-5 text-gray-400 group-hover:text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" /></svg>
                  )}
                </div>
                <p className="text-xs font-semibold text-gray-300 group-hover:text-white transition-colors">Upload CSV File</p>
                <p className="text-[10px] text-gray-500 mt-0.5">Drag & drop or click</p>
              </div>
              <input type="file" accept=".csv" onChange={handleFileUpload} className="hidden" disabled={uploading} />
            </label>

            {/* Upload Status */}
            {uploadResult && (
              <div className={`mt-3 p-2.5 rounded-lg border text-center ${uploadResult.status === 'success' ? 'bg-green-500/10 border-green-500/20' : 'bg-red-500/10 border-red-500/20'}`}>
                <p className={`text-xs font-bold ${uploadResult.status === 'success' ? 'text-green-400' : 'text-red-400'}`}>
                  {uploadResult.status === 'success' ? '✓ Upload Processed' : '✗ Upload Failed'}
                </p>
                {uploadResult.status === 'success' && <p className="text-[10px] text-green-300/60 mt-0.5">{uploadResult.valid_rows} comments loaded</p>}
              </div>
            )}

            {/* Recent Articles List */}
            <div className="card p-4 h-[400px] flex flex-col">
              <h3 className="text-xs font-bold text-gray-400 uppercase tracking-widest mb-4">Recent Analyses</h3>
              <div className="flex-1 overflow-y-auto custom-scrollbar pr-2 space-y-2">
                {articles.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-center p-4">
                    <div className="w-12 h-12 bg-zinc-800/50 rounded-full flex items-center justify-center mb-2">
                      <svg className="w-6 h-6 text-zinc-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                    </div>
                    <p className="text-xs text-gray-500">No articles yet.</p>
                  </div>
                ) : (
                  articles.map((article) => (
                    <button
                      key={article.id}
                      onClick={() => loadAllAnalytics(article.id)}
                      className={`w-full text-left p-3 rounded-lg transition-all border group relative overflow-hidden ${selectedArticle?.id === article.id
                        ? 'bg-white/10 border-white/50 shadow-[0_0_10px_rgba(255,255,255,0.1)]'
                        : 'bg-zinc-800/30 border-transparent hover:bg-zinc-800/60 hover:border-zinc-600'
                        }`}
                    >
                      {selectedArticle?.id === article.id && <div className="absolute left-0 top-0 bottom-0 w-1 bg-white"></div>}
                      <h4 className={`text-xs font-bold line-clamp-2 mb-2 ${selectedArticle?.id === article.id ? 'text-white' : 'text-gray-300 group-hover:text-white'}`}>
                        {article.title}
                      </h4>
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] text-gray-500 flex items-center gap-1">
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" /></svg>
                          {article.total_comments}
                        </span>
                        <span className={`badge ${getRiskBadgeColor(article.risk_level)} text-[9px] uppercase`}>
                          {getRiskLabel(article.risk_level)}
                        </span>
                      </div>
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Main Dashboard Area */}
          <div className="col-span-12 lg:col-span-9">
            {loading ? (
              <div className="h-[600px] flex flex-col items-center justify-center p-8">
                <div className="relative mb-8">
                  <div className="w-16 h-16 border-4 border-zinc-700 border-t-white rounded-full animate-spin"></div>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-8 h-8 bg-white/10 rounded-full animate-pulse"></div>
                  </div>
                </div>
                <h3 className="text-xl font-bold text-gray-200 animate-pulse">Fetching article & comments...</h3>
                <p className="text-sm text-gray-500 mt-2">AI is analyzing sentiment, risk, and quality patterns</p>
              </div>
            ) : !selectedArticle ? (
              <div className="card h-[calc(100vh-8rem)] flex items-center justify-center p-8 bg-gradient-to-br from-zinc-900 via-[#18181b] to-zinc-900 border border-zinc-800">
                <div className="max-w-md text-center">
                  <div className="w-32 h-32 mx-auto bg-zinc-800/50 rounded-full flex items-center justify-center mb-8 relative border border-zinc-700 shadow-[0_0_50px_rgba(255,255,255,0.05)]">
                    <span className="absolute animate-ping inline-flex h-full w-full rounded-full bg-white opacity-5"></span>
                    <svg className="w-16 h-16 text-zinc-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                    </svg>
                  </div>
                  <h2 className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-gray-100 to-gray-400 mb-3">Ready to Analyze</h2>
                  <p className="text-gray-400 mb-8 leading-relaxed">
                    Paste a news article URL or upload a CSV to get meaningful insights.
                    Our AI detects escalation risks, sentiment shifts, and content quality in seconds.
                  </p>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-zinc-800/30 border border-zinc-700 hover:bg-zinc-800/50 transition-colors text-left">
                      <div className="text-white mb-2 font-bold text-lg">⚡ Velocity</div>
                      <p className="text-xs text-gray-500">Track comment speed & volume</p>
                    </div>
                    <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700 hover:bg-slate-800/50 transition-colors text-left">
                      <div className="text-red-500 mb-2 font-bold text-lg">⚠️ Risk</div>
                      <p className="text-xs text-gray-500">Detect hostile escalation early</p>
                    </div>
                  </div>
                </div>
              </div>
            ) : selectedArticle.total_comments === 0 ? (
              // Empty State for 0 Comments
              <div className="card h-full flex items-center justify-center p-8">
                <div className="text-center max-w-md">
                  <div className="w-24 h-24 mx-auto bg-zinc-800/30 rounded-full flex items-center justify-center mb-6">
                    <svg className="w-12 h-12 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" /></svg>
                  </div>
                  <h3 className="text-xl font-bold text-gray-200 mb-2">No comments found</h3>
                  <p className="text-gray-400 mb-6 text-sm">
                    We couldn't scrape any comments for this article. This might be because:
                  </p>
                  <ul className="text-left text-sm text-gray-400 space-y-2 mb-8 bg-zinc-900/50 p-4 rounded-lg border border-zinc-800">
                    <li className="flex items-center gap-2">🔹 Comments are disabled on the source site</li>
                    <li className="flex items-center gap-2">🔹 The site uses a paywall or login</li>
                    <li className="flex items-center gap-2">🔹 The comment system is not yet supported</li>
                  </ul>
                  <button onClick={() => setArticleUrl('')} className="btn-primary">
                    Try Another Article
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-6 animate-fade-in pb-12">
                {/* Article Header */}
                <div className="card p-6 bg-gradient-to-r from-zinc-900 to-zinc-800/50">
                  <div className="flex flex-col md:flex-row gap-4 justify-between items-start">
                    <div className="space-y-2">
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-bold text-zinc-300 uppercase tracking-wider bg-zinc-800 px-2 py-0.5 rounded border border-zinc-700">
                          {selectedArticle.category || 'News'}
                        </span>
                        <span className="text-[10px] text-gray-500">•</span>
                        <span className="text-[10px] text-gray-400">Analysis ID: {selectedArticle.id.slice(0, 8)}</span>
                      </div>
                      <h1 className="text-2xl md:text-3xl font-bold text-white leading-tight max-w-3xl">
                        {selectedArticle.title}
                      </h1>
                      <a href={selectedArticle.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-sm text-zinc-300 hover:text-white transition-colors">
                        View Source Article
                        <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
                      </a>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <p className="text-3xl font-bold text-gray-100">{selectedArticle.total_comments}</p>
                        <p className="text-xs text-gray-400 uppercase tracking-wider">Comments</p>
                      </div>
                    </div>
                  </div>
                </div>

                {/* KPI Metrics Grid */}
                {escalation?.signals && (
                  <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
                    {/* Activity Card */}
                    <MetricCard
                      title="Activity Metrics"
                      glowColor="blue"
                      tooltip="Measures volume and repetition of comments"
                      icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>}
                    >
                      <div className="mt-2 space-y-4">
                        <div className="flex items-center justify-between">
                          <div className="text-sm text-gray-400">Total Volume</div>
                          <div className="text-xl font-bold text-white">{selectedArticle.total_comments}</div>
                        </div>
                        <ScoreBar label="Comment Velocity" score={escalation.signals.velocity_score} />
                        <ScoreBar label="Repetition Pattern" score={escalation.signals.repetition_score} />
                        <div className="pt-2 border-t border-zinc-700/50">
                          <p className="text-xs text-gray-400 italic">
                            "{escalation.signals.velocity_score > 70 ? 'Rapid influx of comments detected.' : 'Normal commenting pace.'}"
                          </p>
                        </div>
                      </div>
                    </MetricCard>

                    {/* Emotion Card */}
                    <MetricCard
                      title="Emotion & Tone"
                      glowColor="purple"
                      tooltip="Analyzes sentiment shift and toxicity levels"
                      icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>}
                    >
                      <div className="mt-2 space-y-4">
                        <ScoreBar label="Sentiment Shift" score={escalation.signals.sentiment_shift_score} />
                        <ScoreBar label="Toxicity Level" score={escalation.signals.toxicity_score} invert={true} />

                        {/* Mini Pie for Sentiment */}
                        <div className="flex items-center gap-4 mt-3 pt-3 border-t border-zinc-700/50">
                          <div className="h-12 w-12 relative">
                            <ResponsiveContainer width="100%" height="100%">
                              <PieChart>
                                <Pie
                                  data={[
                                    { name: 'Positive', value: analytics?.sentiment?.distribution?.positive || 0 },
                                    { name: 'Neutral', value: analytics?.sentiment?.distribution?.neutral || 0 },
                                    { name: 'Negative', value: analytics?.sentiment?.distribution?.negative || 0 }
                                  ]}
                                  cx="50%" cy="50%" innerRadius={15} outerRadius={24} paddingAngle={0} dataKey="value" stroke="none"
                                >
                                  <Cell fill={COLORS.positive} />
                                  <Cell fill={COLORS.neutral} />
                                  <Cell fill={COLORS.negative} />
                                </Pie>
                                <RechartsTooltip contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '8px', color: '#f3f4f6' }} />
                              </PieChart>
                            </ResponsiveContainer>
                          </div>
                          <div className="flex-1">
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-green-400">Pos {analytics?.sentiment?.distribution?.positive}</span>
                              <span className="text-red-400">Neg {analytics?.sentiment?.distribution?.negative}</span>
                            </div>
                            <div className="h-1.5 w-full bg-zinc-700 rounded-full flex overflow-hidden">
                              <div style={{ width: `${(analytics?.sentiment?.distribution?.positive / (selectedArticle.total_comments || 1)) * 100}%` }} className="bg-green-500 h-full"></div>
                              <div style={{ width: `${(analytics?.sentiment?.distribution?.neutral / (selectedArticle.total_comments || 1)) * 100}%` }} className="bg-gray-500 h-full"></div>
                              <div style={{ width: `${(analytics?.sentiment?.distribution?.negative / (selectedArticle.total_comments || 1)) * 100}%` }} className="bg-red-500 h-full"></div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </MetricCard>

                    {/* Risk Card */}
                    <MetricCard
                      title="Risk Assessment"
                      glowColor="red"
                      tooltip="Predicts potential controversy and escalation"
                      icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>}
                    >
                      <div className="mt-2 space-y-4">
                        <div className="flex items-center justify-between mb-2">
                          <div className="text-sm text-gray-400">Risk Status</div>
                          <span className={`badge ${getRiskBadgeColor(escalation.risk_level)} px-3 py-1 text-xs font-bold uppercase`}>
                            {getRiskLabel(escalation.risk_level)}
                          </span>
                        </div>

                        <div className="relative pt-2 text-center">
                          <div className="text-4xl font-black text-white mb-1">{escalation.escalation_score.toFixed(0)}<span className="text-lg text-gray-500 font-normal">/100</span></div>
                          <p className="text-xs uppercase tracking-widest text-gray-500">Escalation Score</p>
                        </div>

                        <div className="pt-2 border-t border-zinc-700/50">
                          <p className="text-xs text-red-300 leading-snug">
                            {escalation.explanation?.split('.')[0]}.
                          </p>
                        </div>
                      </div>
                    </MetricCard>

                    {/* Trust Card (Moved Here) */}
                    {trust && (
                      <div className="h-full">
                        <TrustMeter
                          trustLabel={trust.trust_label}
                          trustPercentage={trust.trust_percentage}
                          trustSignalCount={trust.trust_signal_count}
                          distrustSignalCount={trust.distrust_signal_count}
                          examples={trust.examples}
                        />
                      </div>
                    )}
                  </div>
                )}

                {/* Quality Dashboard (Full Width) */}
                {quality && (
                  <div>
                    <QualityDashboard qualityData={quality} />
                  </div>
                )}

                {/* Comment List Section */}
                <div className="card">
                  <div className="p-4 border-b border-zinc-800 flex justify-between items-center">
                    <h3 className="text-base font-semibold text-gray-200">Recent Comments</h3>
                    <span className="text-xs text-gray-500">Showing latest 10</span>
                  </div>
                  <div className="divide-y divide-zinc-800/50">
                    {analytics?.comments?.slice(0, 10).map((comment: any, index: number) => (
                      <div
                        key={index}
                        className="p-4 hover:bg-zinc-800/30 transition-colors group"
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <div className="w-6 h-6 rounded-full bg-zinc-700 flex items-center justify-center text-[10px] text-gray-400">
                              {comment.author?.[0]?.toUpperCase() || 'U'}
                            </div>
                            <span className="text-xs font-bold text-gray-300">{comment.author}</span>
                          </div>
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-medium border ${comment.sentiment === 'positive'
                              ? 'bg-green-500/10 text-green-400 border-green-500/20'
                              : comment.sentiment === 'negative'
                                ? 'bg-red-500/10 text-red-400 border-red-500/20'
                                : 'bg-zinc-500/10 text-zinc-400 border-zinc-500/20'
                              }`}
                          >
                            {comment.sentiment}
                          </span>
                        </div>
                        <p className="text-sm text-gray-400 leading-relaxed group-hover:text-gray-200 transition-colors line-clamp-3 break-words">
                          {comment.content}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>

              </div>
            )}
          </div>
        </div>
      </div>
    </div >
  );
}
