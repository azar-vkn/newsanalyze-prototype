'use client';

import { useState } from 'react';
import axios from 'axios';
import { useRouter } from 'next/navigation';
import Link from 'next/link';

const API_BASE = 'http://127.0.0.1:8000';

export default function LoginPage() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const router = useRouter();

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        const formData = new FormData();
        formData.append('username', email); // OAuth2PasswordRequestForm expects 'username'
        formData.append('password', password);

        try {
            const response = await axios.post(`${API_BASE}/token`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            const { access_token } = response.data;
            localStorage.setItem('token', access_token);
            router.push('/');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-[#09090b] flex flex-col items-center justify-center p-4 selection:bg-white/20">
            {/* Logo */}
            <div className="flex items-center gap-3 mb-8">
                <div className="w-14 h-14 bg-zinc-900 rounded-2xl flex items-center justify-center shadow-lg shadow-black/50 border border-zinc-800">
                    <svg className="w-8 h-8" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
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
                    <h1 className="text-xl font-bold text-white">NewsAnalyzer.AI</h1>
                    <p className="text-[10px] text-gray-400 font-medium tracking-widest uppercase">Secure Access Dashboard</p>
                </div>
            </div>

            <div className="w-full max-w-md bg-zinc-900/50 border border-zinc-800 rounded-2xl p-8 backdrop-blur-sm shadow-xl">
                <h2 className="text-2xl font-bold text-white mb-6 text-center">Welcome Back</h2>

                {error && (
                    <div className="mb-6 p-3 bg-red-500/10 border border-red-500/20 rounded-lg flex items-center gap-2 text-red-400 text-sm">
                        <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                        {error}
                    </div>
                )}

                <form onSubmit={handleLogin} className="space-y-4">
                    <div>
                        <label className="block text-xs font-semibold text-gray-400 mb-1.5 uppercase tracking-wide">Email Address</label>
                        <input
                            type="email"
                            required
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-3 text-white placeholder:text-zinc-600 focus:border-white/30 focus:ring-1 focus:ring-white/30 outline-none transition-all"
                            placeholder="name@example.com"
                        />
                    </div>

                    <div>
                        <label className="block text-xs font-semibold text-gray-400 mb-1.5 uppercase tracking-wide flex justify-between">
                            Password
                            <a href="#" className="text-zinc-500 hover:text-white transition-colors">Forgot?</a>
                        </label>
                        <input
                            type="password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-3 text-white placeholder:text-zinc-600 focus:border-white/30 focus:ring-1 focus:ring-white/30 outline-none transition-all"
                            placeholder="••••••••"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-white text-black font-bold py-3 rounded-lg hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed mt-2"
                    >
                        {loading ? 'Signing in...' : 'Sign In'}
                    </button>
                </form>

                <div className="mt-6 text-center text-sm text-gray-500">
                    Don't have an account?{' '}
                    <Link href="/signup" className="text-white font-medium hover:underline">
                        Create Account
                    </Link>
                </div>
            </div>

            <p className="mt-8 text-xs text-zinc-600">
                © 2024 NewsAnalyzer.AI. Secure Enterprise System.
            </p>
        </div>
    );
}
