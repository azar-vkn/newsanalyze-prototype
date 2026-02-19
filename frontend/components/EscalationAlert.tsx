'use client';

interface EscalationAlertProps {
    riskLevel: string;
    escalationScore: number;
    signals: {
        velocity_score: number;
        sentiment_shift_score: number;
        toxicity_score: number;
        repetition_score: number;
    };
    explanation: string;
}

export default function EscalationAlert({
    riskLevel,
    escalationScore,
    signals,
    explanation
}: EscalationAlertProps) {
    const getRiskConfig = () => {
        switch (riskLevel?.toLowerCase()) {
            case 'high_risk':
                return {
                    label: 'High Risk',
                    color: 'zinc',
                    bgClass: 'bg-white/10',
                    borderClass: 'border-white/50',
                    textClass: 'text-white',
                    badgeClass: 'bg-white/20 text-white border border-white/50',
                    icon: '🚨'
                };
            case 'escalating':
                return {
                    label: 'Escalating',
                    color: 'zinc',
                    bgClass: 'bg-zinc-500/10',
                    borderClass: 'border-zinc-500/50',
                    textClass: 'text-zinc-300',
                    badgeClass: 'bg-zinc-500/30 text-zinc-300 border border-zinc-500',
                    icon: '⚠️'
                };
            default:
                return {
                    label: 'Stable',
                    color: 'zinc',
                    bgClass: 'bg-zinc-800/10',
                    borderClass: 'border-zinc-800/50',
                    textClass: 'text-zinc-500',
                    badgeClass: 'bg-zinc-800/30 text-zinc-500 border border-zinc-800',
                    icon: '✓'
                };
        }
    };

    const config = getRiskConfig();

    const getSignalColor = (score: number) => {
        if (score >= 70) return 'bg-white'; // High
        if (score >= 40) return 'bg-zinc-400'; // Medium
        return 'bg-zinc-700'; // Low
    };

    const signalData = [
        { name: 'Comment Velocity', score: signals?.velocity_score ?? 0, icon: '⚡' },
        { name: 'Sentiment Shift', score: signals?.sentiment_shift_score ?? 0, icon: '📊' },
        { name: 'Toxicity Level', score: signals?.toxicity_score ?? 0, icon: '⚠️' },
        { name: 'Repetition Pattern', score: signals?.repetition_score ?? 0, icon: '🔄' }
    ];

    return (
        <div className={`card border text-left ${config.borderClass} ${config.bgClass}`}>
            <div className="flex items-start justify-between mb-6">
                <div className="flex items-center gap-4">
                    <div className="text-3xl p-2 bg-zinc-800/50 rounded-lg border border-zinc-700">{config.icon}</div>
                    <div>
                        <h3 className="text-lg font-bold text-gray-100">Escalation Detection</h3>
                        <p className="text-sm text-gray-400">Real-time controversy monitoring</p>
                    </div>
                </div>
                <div className="text-right">
                    <span className={`inline-flex items-center px-3 py-1 rounded-lg font-semibold text-xs ${config.badgeClass}`}>
                        {config.label}
                    </span>
                    <p className="text-xs text-gray-400 mt-2">
                        Risk Score: <span className={`font-bold text-lg ${config.textClass}`}>{(escalationScore ?? 0).toFixed(1)}</span>/100
                    </p>
                </div>
            </div>

            {/* Escalation Score Bar */}
            <div className="mb-8">
                <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-gray-500">Escalation Intensity</span>
                    <span className={`text-xs font-bold ${config.textClass}`}>{(escalationScore ?? 0).toFixed(1)}%</span>
                </div>
                <div className="w-full bg-zinc-700/50 rounded-full h-2 overflow-hidden">
                    <div
                        className={`h-full rounded-full transition-all duration-1000 ease-out shadow-[0_0_10px_currentColor] ${(escalationScore ?? 0) >= 70 ? 'bg-white text-white' :
                            (escalationScore ?? 0) >= 40 ? 'bg-zinc-400 text-zinc-400' :
                                'bg-zinc-600 text-zinc-600'
                            }`}
                        style={{ width: `${escalationScore ?? 0}%` }}
                    ></div>
                </div>
            </div>

            {/* Signal Breakdown */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
                {signalData.map((signal, index) => (
                    <div key={index} className="bg-zinc-800/40 rounded-lg p-4 border border-zinc-700/50 hover:bg-zinc-800/60 transition-colors">
                        <div className="flex items-center justify-between mb-3">
                            <div className="flex items-center gap-3">
                                <span className="text-lg opacity-80">{signal.icon}</span>
                                <span className="text-xs font-semibold text-gray-300">{signal.name}</span>
                            </div>
                            <span className="text-xs font-bold text-gray-100">{signal.score.toFixed(1)}</span>
                        </div>
                        <div className="w-full bg-zinc-700 rounded-full h-1.5 overflow-hidden">
                            <div
                                className={`h-full rounded-full transition-all duration-1000 ${getSignalColor(signal.score)}`}
                                style={{ width: `${signal.score}%` }}
                            ></div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Explanation */}
            <div className="bg-zinc-800/30 rounded-lg p-4 border border-zinc-700/50">
                <h4 className="text-xs font-bold text-gray-300 mb-2 flex items-center gap-2 uppercase tracking-wide">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    Analysis Explanation
                </h4>
                <p className="text-sm text-gray-400 whitespace-pre-line leading-relaxed pl-6 border-l-2 border-white/30">{explanation}</p>
            </div>
        </div>
    );
}
