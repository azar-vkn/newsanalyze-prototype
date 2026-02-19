'use client';

interface TrustMeterProps {
    trustLabel: string;
    trustPercentage: number;
    trustSignalCount: number;
    distrustSignalCount: number;
    examples: {
        trust: Array<{ text: string; author: string; keywords: string[] }>;
        distrust: Array<{ text: string; author: string; keywords: string[] }>;
    };
}

export default function TrustMeter({
    trustLabel,
    trustPercentage,
    trustSignalCount,
    distrustSignalCount,
    examples
}: TrustMeterProps) {
    const getTrustConfig = () => {
        const percentage = trustPercentage ?? 0;
        if (percentage >= 60) {
            return {
                label: 'High Trust',
                color: 'zinc',
                strokeColor: '#fafafa', // zinc-50
                bgClass: 'bg-white/10',
                textClass: 'text-white',
                badgeClass: 'bg-white/10 text-white border-white/20',
                barClass: 'bg-white',
                icon: '✓'
            };
        } else if (percentage >= 40) {
            return {
                label: 'Mixed Trust',
                color: 'zinc',
                strokeColor: '#a1a1aa', // zinc-400
                bgClass: 'bg-zinc-500/10',
                textClass: 'text-zinc-400',
                badgeClass: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/20',
                barClass: 'bg-zinc-400',
                icon: '~'
            };
        } else {
            return {
                label: 'Low Trust',
                color: 'zinc',
                strokeColor: '#52525b', // zinc-600
                bgClass: 'bg-zinc-800/50',
                textClass: 'text-zinc-500',
                badgeClass: 'bg-zinc-800/50 text-zinc-500 border-zinc-700/50',
                barClass: 'bg-zinc-600',
                icon: '✗'
            };
        }
    };

    const config = getTrustConfig();
    const circumference = 2 * Math.PI * 32; // r=32 for smaller circle
    const strokeDashoffset = circumference - ((trustPercentage ?? 0) / 100) * circumference;

    return (
        <div className={`card h-full flex flex-col p-5 border-t-4 ${(trustPercentage ?? 0) >= 60 ? 'border-t-white/50' :
            (trustPercentage ?? 0) >= 40 ? 'border-t-zinc-400/50' :
                'border-t-zinc-600/50'
            } hover:shadow-[0_0_20px_rgba(255,255,255,0.05)] transition-all`}>

            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-2">
                    <div className={`p-2 rounded-lg ${config.bgClass} ${config.textClass}`}>
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                    </div>
                    <h3 className="text-sm font-bold text-gray-200 uppercase tracking-wider flex items-center gap-2">
                        Trust Analysis
                    </h3>
                </div>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wide border ${config.badgeClass}`}>
                    {config.label}
                </span>
            </div>

            <div className="flex flex-col gap-4 items-center flex-1 py-1">
                {/* Gauge & Stats */}
                <div className="flex flex-col items-center gap-1">
                    <div className="relative w-28 h-28">
                        <svg className="w-full h-full transform -rotate-90">
                            {/* Background Circle */}
                            <circle
                                cx="56"
                                cy="56"
                                r="32"
                                stroke="#27272a" // zinc-800
                                strokeWidth="5"
                                fill="none"
                            />
                            {/* Progress Circle */}
                            <circle
                                cx="56"
                                cy="56"
                                r="32"
                                stroke={config.strokeColor}
                                strokeWidth="5"
                                fill="none"
                                strokeDasharray={circumference}
                                strokeDashoffset={strokeDashoffset}
                                strokeLinecap="round"
                                className="transition-all duration-1000 ease-out"
                            />
                        </svg>
                        <div className="absolute inset-0 flex flex-col items-center justify-center">
                            <span className="text-2xl font-black text-gray-100">
                                {(trustPercentage ?? 0).toFixed(0)}<span className="text-xs font-medium text-gray-500">%</span>
                            </span>
                        </div>
                    </div>
                </div>

                {/* Right: Key Examples */}
                <div className="w-full space-y-2">
                    {examples.trust.length > 0 && (
                        <div>
                            <p className="text-[9px] font-bold text-white uppercase tracking-wider mb-1 flex items-center gap-1">
                                <span className="w-1.5 h-1.5 rounded-full bg-white"></span>
                                Top Endorsement
                            </p>
                            <div className="bg-zinc-800/40 rounded-lg p-2 border border-zinc-700/50 hover:bg-zinc-800/60 transition-colors">
                                <p className="text-[10px] text-gray-300 italic line-clamp-2">"{examples.trust[0].text}"</p>
                            </div>
                        </div>
                    )}

                    {examples.distrust.length > 0 && (
                        <div>
                            <p className="text-[9px] font-bold text-zinc-500 uppercase tracking-wider mb-1 flex items-center gap-1">
                                <span className="w-1.5 h-1.5 rounded-full bg-zinc-600"></span>
                                Top Criticism
                            </p>
                            <div className="bg-zinc-800/40 rounded-lg p-2 border border-zinc-700/50 hover:bg-zinc-800/60 transition-colors">
                                <p className="text-[10px] text-gray-300 italic line-clamp-2">"{examples.distrust[0].text}"</p>
                            </div>
                        </div>
                    )}

                    {examples.trust.length === 0 && examples.distrust.length === 0 && (
                        <div className="h-full flex items-center justify-center text-gray-500 text-xs italic">
                            No specific trust signals detected.
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
