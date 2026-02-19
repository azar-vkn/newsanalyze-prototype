// URL Scraping Component
// Add this to your main page component

import { useState } from 'react';

export function URLScrapingSection() {
    const [articleUrl, setArticleUrl] = useState('');
    const [scraping, setScraping] = useState(false);
    const [scrapeResult, setScrapeResult] = useState<{
        status: 'success' | 'error';
        message?: string;
        total_comments?: number;
    } | null>(null);

    const handleUrlScrape = async () => {
        if (!articleUrl.trim()) return;

        setScraping(true);
        setScrapeResult(null);

        try {
            const response = await fetch('http://localhost:8000/api/v1/articles/scrape', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ url: articleUrl }),
            });

            const data = await response.json();

            if (response.ok) {
                setScrapeResult({
                    status: 'success',
                    total_comments: data.total_comments || 0,
                });
                // Refresh the article list
                window.location.reload();
            } else {
                setScrapeResult({
                    status: 'error',
                    message: data.detail || 'Failed to scrape article',
                });
            }
        } catch (error) {
            setScrapeResult({
                status: 'error',
                message: 'Network error. Please check if backend is running.',
            });
        } finally {
            setScraping(false);
        }
    };

    return (
        <div className="mb-3 pb-3 border-b border-gray-200">
            <p className="text-xs font-semibold text-gray-700 mb-2">Or paste article URL</p>
            <input
                type="url"
                value={articleUrl}
                onChange={(e) => setArticleUrl(e.target.value)}
                placeholder="https://www.ndtv.com/article..."
                className="w-full px-3 py-2 text-xs border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={scraping}
                onKeyPress={(e) => e.key === 'Enter' && handleUrlScrape()}
            />

            <button
                onClick={handleUrlScrape}
                disabled={!articleUrl.trim() || scraping}
                className="w-full mt-2 px-3 py-2 bg-blue-600 text-white text-xs font-medium rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
            >
                {scraping ? (
                    <span className="flex items-center justify-center gap-2">
                        <div className="animate-spin w-3 h-3 border-2 border-white border-t-transparent rounded-full"></div>
                        Analyzing...
                    </span>
                ) : (
                    '🔍 Analyze Article'
                )}
            </button>

            {/* Loading State */}
            {scraping && (
                <div className="mt-3 p-3 bg-blue-50 rounded-lg">
                    <div className="flex items-center gap-2">
                        <div className="animate-pulse w-2 h-2 bg-blue-600 rounded-full"></div>
                        <p className="text-xs text-blue-700 font-medium">
                            Scraping and analyzing article...
                        </p>
                    </div>
                </div>
            )}

            {/* Result Messages */}
            {scrapeResult && (
                <div className={`mt-3 p-3 rounded-lg ${scrapeResult.status === 'success' ? 'bg-green-50' : 'bg-red-50'
                    }`}>
                    {scrapeResult.status === 'success' ? (
                        <div>
                            <p className="text-xs font-semibold text-green-800">
                                ✓ Article Analyzed!
                            </p>
                            <p className="text-xs text-green-700 mt-1">
                                {scrapeResult.total_comments} comments processed
                            </p>
                            <p className="text-xs text-green-600 mt-1">
                                All analyses completed!
                            </p>
                        </div>
                    ) : (
                        <div>
                            <p className="text-xs font-semibold text-red-800">
                                ✗ Scraping Failed
                            </p>
                            <p className="text-xs text-red-700 mt-1">
                                {scrapeResult.message}
                            </p>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
