'use client';

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

interface QualityData {
    total_comments: number;
    distribution: {
        high: number;
        medium: number;
        low: number;
        high_pct: number;
        medium_pct: number;
        low_pct: number;
    };
    average_scores: {
        quality: number;
        civility: number;
        depth: number;
    };
    editors_picks_count: number;
    top_comments: Array<{
        id: string;
        content: string;
        author: string;
        sentiment: string;
    }>;
    flagged_comments: Array<{
        id: string;
        content: string;
        author: string;
        sentiment: string;
    }>;
}

interface QualityDashboardProps {
    qualityData: QualityData;
}

const QUALITY_COLORS = {
    high: '#22C55E', // Green-500
    medium: '#F59E0B', // Amber-500 (Orange-ish)
    low: '#EF4444'  // Red-500
};

export default function QualityDashboard({ qualityData }: QualityDashboardProps) {
    const distributionData = [
        { name: 'High Quality', value: qualityData?.distribution?.high ?? 0, pct: qualityData?.distribution?.high_pct ?? 0 },
        { name: 'Medium Quality', value: qualityData?.distribution?.medium ?? 0, pct: qualityData?.distribution?.medium_pct ?? 0 },
        { name: 'Low Quality', value: qualityData?.distribution?.low ?? 0, pct: qualityData?.distribution?.low_pct ?? 0 }
    ];

    const scoresData = [
        { name: 'Overall Quality', score: qualityData?.average_scores?.quality ?? 0 },
        { name: 'Civility', score: qualityData?.average_scores?.civility ?? 0 },
        { name: 'Depth & Reasoning', score: qualityData?.average_scores?.depth ?? 0 }
    ];

    return (
        <div className="space-y-6">
            {/* Header Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-white/10 rounded-xl p-4 border border-white/20">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-xs font-semibold text-white uppercase tracking-wider">High Quality</p>
                            <p className="text-3xl font-bold text-white">{qualityData?.distribution?.high ?? 0}</p>
                            <p className="text-[10px] text-gray-400 mt-1">{(qualityData?.distribution?.high_pct ?? 0).toFixed(1)}% of total</p>
                        </div>
                        <div className="text-2xl p-2 bg-white/10 rounded-lg">✨</div>
                    </div>
                </div>

                <div className="bg-zinc-500/10 rounded-xl p-4 border border-zinc-500/20">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">Medium Quality</p>
                            <p className="text-3xl font-bold text-zinc-400">{qualityData?.distribution?.medium ?? 0}</p>
                            <p className="text-[10px] text-zinc-500 mt-1">{(qualityData?.distribution?.medium_pct ?? 0).toFixed(1)}% of total</p>
                        </div>
                        <div className="text-2xl p-2 bg-zinc-500/10 rounded-lg">📝</div>
                    </div>
                </div>

                <div className="bg-zinc-800/50 rounded-xl p-4 border border-zinc-700/50">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Low Quality</p>
                            <p className="text-3xl font-bold text-zinc-500">{qualityData?.distribution?.low ?? 0}</p>
                            <p className="text-[10px] text-zinc-600 mt-1">{(qualityData?.distribution?.low_pct ?? 0).toFixed(1)}% of total</p>
                        </div>
                        <div className="text-2xl p-2 bg-zinc-800/50 rounded-lg">⚠️</div>
                    </div>
                </div>

                <div className="bg-white/5 rounded-xl p-4 border border-white/10">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-xs font-semibold text-zinc-200 uppercase tracking-wider">Editor's Picks</p>
                            <p className="text-3xl font-bold text-zinc-200">{qualityData?.editors_picks_count ?? 0}</p>
                            <p className="text-[10px] text-zinc-400 mt-1">Top-tier comments</p>
                        </div>
                        <div className="text-2xl p-2 bg-white/10 rounded-lg">⭐</div>
                    </div>
                </div>
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Distribution Chart */}
                <div className="card p-6">
                    <h4 className="text-base font-semibold text-gray-200 mb-6">Quality Distribution</h4>
                    <ResponsiveContainer width="100%" height={250}>
                        <BarChart data={distributionData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#374151" vertical={false} />
                            <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#9ca3af' }} axisLine={false} tickLine={false} />
                            <YAxis tick={{ fontSize: 12, fill: '#9ca3af' }} axisLine={false} tickLine={false} />
                            <Tooltip
                                contentStyle={{ backgroundColor: '#1e293b', borderColor: '#334155', borderRadius: '8px', color: '#f3f4f6' }}
                            />
                            <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                                {distributionData.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={
                                        index === 0 ? QUALITY_COLORS.high :
                                            index === 1 ? QUALITY_COLORS.medium :
                                                QUALITY_COLORS.low
                                    } />
                                ))}
                            </Bar>
                        </BarChart>
                    </ResponsiveContainer>
                </div>

                {/* Average Scores Chart */}
                <div className="card p-6">
                    <h4 className="text-base font-semibold text-gray-200 mb-6">Average Scores</h4>
                    <ResponsiveContainer width="100%" height={250}>
                        <BarChart data={scoresData} layout="vertical">
                            <CartesianGrid strokeDasharray="3 3" stroke="#374151" horizontal={false} />
                            <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12, fill: '#9ca3af' }} axisLine={false} tickLine={false} />
                            <YAxis dataKey="name" type="category" width={120} tick={{ fontSize: 12, fill: '#9ca3af' }} axisLine={false} tickLine={false} />
                            <Tooltip
                                contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '8px', color: '#f3f4f6' }}
                            />
                            <Bar dataKey="score" radius={[0, 4, 4, 0]} barSize={20}>
                                {scoresData.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={
                                        entry.score >= 70 ? '#22C55E' : // Green
                                            entry.score >= 40 ? '#F59E0B' : // Orange
                                                '#EF4444' // Red
                                    } />
                                ))}
                            </Bar>
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Top Quality Comments */}
                {(qualityData?.top_comments?.length ?? 0) > 0 && (
                    <div className={`card p-6 ${(qualityData?.flagged_comments?.length ?? 0) === 0 ? 'lg:col-span-2' : ''}`}>
                        <div className="flex items-center gap-2 mb-6">
                            <span className="w-1.5 h-1.5 rounded-full bg-white"></span>
                            <h4 className="text-base font-semibold text-gray-200">Top Quality Comments</h4>
                        </div>
                        {/* If expanded, use a grid for the comments */}
                        <div className={(qualityData?.flagged_comments?.length ?? 0) === 0 ? 'grid grid-cols-1 md:grid-cols-3 gap-4' : 'space-y-4'}>
                            {qualityData.top_comments.slice(0, (qualityData?.flagged_comments?.length ?? 0) === 0 ? 3 : 3).map((comment, index) => (
                                <div
                                    key={comment.id}
                                    className="bg-white/5 rounded-lg border border-white/10 p-4 transition-colors hover:bg-white/10 h-full flex flex-col justify-between"
                                >
                                    <p className="text-sm text-gray-300 mb-3 leading-relaxed line-clamp-4 break-words">"{comment.content}"</p>
                                    <div className="flex items-center justify-between mt-auto">
                                        <span className="text-xs text-gray-500 flex items-center gap-1">
                                            <span className="w-4 h-4 rounded-full bg-zinc-800 flex items-center justify-center text-[10px]">👤</span>
                                            {comment.author}
                                        </span>
                                        <div className="flex gap-2">
                                            <span className={`text-[10px] px-2 py-0.5 rounded-full uppercase tracking-wide font-medium ${comment.sentiment === 'positive' ? 'bg-white/10 text-white border border-white/20' :
                                                comment.sentiment === 'negative' ? 'bg-zinc-800 text-zinc-500 border border-zinc-700' :
                                                    'bg-zinc-700 text-gray-400 border border-zinc-600'
                                                }`}>
                                                {comment.sentiment}
                                            </span>
                                            {index < 3 && (
                                                <span className="text-[10px] px-2 py-0.5 bg-white/20 text-white rounded-full uppercase tracking-wide border border-white/30 font-medium">
                                                    #{index + 1}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Flagged Comments - Only show if exists */}
                {(qualityData?.flagged_comments?.length ?? 0) > 0 && (
                    <div className="card p-6">
                        <div className="flex items-center gap-2 mb-6">
                            <span className="w-1.5 h-1.5 rounded-full bg-zinc-600"></span>
                            <h4 className="text-base font-semibold text-gray-200">Flagged for Review</h4>
                        </div>
                        <div className="space-y-4">
                            {qualityData.flagged_comments.slice(0, 3).map((comment) => (
                                <div
                                    key={comment.id}
                                    className="bg-zinc-900/50 rounded-lg border border-zinc-800 p-4 transition-colors hover:bg-zinc-800"
                                >
                                    <p className="text-sm text-gray-300 mb-3 leading-relaxed line-clamp-4 break-words">"{comment.content}"</p>
                                    <div className="flex items-center justify-between">
                                        <span className="text-xs text-gray-500 flex items-center gap-1">
                                            <span className="w-4 h-4 rounded-full bg-zinc-800 flex items-center justify-center text-[10px]">👤</span>
                                            {comment.author}
                                        </span>
                                        <div className="flex gap-2">
                                            <span className={`text-[10px] px-2 py-0.5 rounded-full uppercase tracking-wide font-medium ${comment.sentiment === 'positive' ? 'bg-white/10 text-white border border-white/20' :
                                                comment.sentiment === 'negative' ? 'bg-zinc-800 text-zinc-500 border border-zinc-700' :
                                                    'bg-zinc-700 text-gray-400 border border-zinc-600'
                                                }`}>
                                                {comment.sentiment}
                                            </span>
                                            <span className="text-[10px] px-2 py-0.5 bg-zinc-800 text-zinc-400 rounded-full uppercase tracking-wide border border-zinc-700 font-medium">
                                                Review
                                            </span>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </div>

            {/* Quality Insights */}
            <div className="bg-zinc-800/60 rounded-xl p-6 border border-zinc-700/50 backdrop-blur-sm">
                <h4 className="text-sm font-bold text-gray-200 mb-6 uppercase tracking-wider flex items-center gap-2">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    AI Quality Insights
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="bg-zinc-900/40 rounded-xl p-5 border border-zinc-700/50">
                        <p className="text-xs text-gray-400 mb-2 uppercase tracking-wide">Overall Quality</p>
                        <div className="flex items-end gap-2 mb-3">
                            <p className="text-3xl font-bold text-white">{(qualityData?.average_scores?.quality ?? 0).toFixed(1)}</p>
                            <p className="text-xs text-gray-500 mb-1.5">/100</p>
                        </div>
                        <div className="w-full bg-zinc-700/50 rounded-full h-1.5">
                            <div
                                className={`h-1.5 rounded-full transition-all duration-500 shadow-[0_0_10px_currentColor] ${(qualityData?.average_scores?.quality ?? 0) >= 70 ? 'bg-green-500 text-green-500' :
                                        (qualityData?.average_scores?.quality ?? 0) >= 40 ? 'bg-orange-500 text-orange-500' :
                                            'bg-red-500 text-red-500'
                                    }`}
                                style={{ width: `${qualityData?.average_scores?.quality ?? 0}%` }}
                            ></div>
                        </div>
                    </div>

                    <div className="bg-zinc-900/40 rounded-xl p-5 border border-zinc-700/50">
                        <p className="text-xs text-gray-400 mb-2 uppercase tracking-wide">Civility Level</p>
                        <div className="flex items-end gap-2 mb-3">
                            <p className="text-3xl font-bold text-zinc-300">{(qualityData?.average_scores?.civility ?? 0).toFixed(1)}</p>
                            <p className="text-xs text-gray-500 mb-1.5">/100</p>
                        </div>
                        <div className="w-full bg-zinc-700/50 rounded-full h-1.5">
                            <div
                                className={`h-1.5 rounded-full transition-all duration-500 shadow-[0_0_10px_currentColor] ${(qualityData?.average_scores?.civility ?? 0) >= 70 ? 'bg-green-500 text-green-500' :
                                        (qualityData?.average_scores?.civility ?? 0) >= 40 ? 'bg-orange-500 text-orange-500' :
                                            'bg-red-500 text-red-500'
                                    }`}
                                style={{ width: `${qualityData?.average_scores?.civility ?? 0}%` }}
                            ></div>
                        </div>
                    </div>

                    <div className="bg-zinc-900/40 rounded-xl p-5 border border-zinc-700/50">
                        <p className="text-xs text-gray-400 mb-2 uppercase tracking-wide">Depth & Reasoning</p>
                        <div className="flex items-end gap-2 mb-3">
                            <p className="text-3xl font-bold text-zinc-500">{(qualityData?.average_scores?.depth ?? 0).toFixed(1)}</p>
                            <p className="text-xs text-gray-500 mb-1.5">/100</p>
                        </div>
                        <div className="w-full bg-zinc-700/50 rounded-full h-1.5">
                            <div
                                className={`h-1.5 rounded-full transition-all duration-500 shadow-[0_0_10px_currentColor] ${(qualityData?.average_scores?.depth ?? 0) >= 70 ? 'bg-green-500 text-green-500' :
                                        (qualityData?.average_scores?.depth ?? 0) >= 40 ? 'bg-orange-500 text-orange-500' :
                                            'bg-red-500 text-red-500'
                                    }`}
                                style={{ width: `${qualityData?.average_scores?.depth ?? 0}%` }}
                            ></div>
                        </div>
                    </div>
                </div>

                <div className="mt-6 p-4 bg-zinc-900/80 rounded-lg border border-zinc-800">
                    <p className="text-sm text-gray-300">
                        <span className="font-semibold text-gray-100">AI Recommendation:</span>{' '}
                        {(qualityData?.average_scores?.quality ?? 0) >= 70 ? (
                            <span className="text-white">✓ Excellent discussion quality! Consider featuring top comments.</span>
                        ) : (qualityData?.average_scores?.quality ?? 0) >= 50 ? (
                            <span className="text-zinc-400">⚠ Moderate quality. Encourage more thoughtful engagement.</span>
                        ) : (
                            <span className="text-zinc-600">✗ Low quality detected. Increase moderation and set community guidelines.</span>
                        )}
                    </p>
                </div>
            </div>
        </div>
    );
}
