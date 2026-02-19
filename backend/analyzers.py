"""
Advanced Analysis Modules for News Comment Analyzer
Includes: Escalation Detection, Trust Analysis
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import cosine_similarity
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import numpy as np
import json
import re
import uuid



class EscalationDetector:
    """Detect if an article is escalating into controversy"""
    
    def __init__(self):
        self.toxic_keywords = [
            'hate', 'stupid', 'idiot', 'destroy', 'terrible', 'awful',
            'disgusting', 'pathetic', 'ridiculous', 'garbage', 'trash',
            'worst', 'horrible', 'disaster', 'catastrophe', 'outrage'
        ]
    
    def detect(self, article_id, comments):
        """
        Analyze escalation signals and return risk assessment
        Returns: dict with risk_level, score, signals, explanation
        """
        if len(comments) < 5:
            return self._stable_result(article_id)
        
        # Sort comments by time
        sorted_comments = sorted(comments, key=lambda c: c.comment_time)
        
        # Calculate signals
        velocity_signal = self._calculate_velocity(sorted_comments)
        sentiment_shift = self._calculate_sentiment_shift(sorted_comments)
        toxicity_signal = self._calculate_toxicity(sorted_comments)
        repetition_signal = self._calculate_repetition(sorted_comments)
        
        # Weighted escalation score (0-100)
        escalation_score = (
            velocity_signal * 0.30 +
            sentiment_shift * 0.25 +
            toxicity_signal * 0.25 +
            repetition_signal * 0.20
        )
        
        # Classify risk level
        if escalation_score >= 60:
            risk_level = 'high_risk'
        elif escalation_score >= 30:
            risk_level = 'escalating'
        else:
            risk_level = 'stable'
        
        # Build explanation
        explanation = self._build_explanation(
            risk_level, escalation_score,
            velocity_signal, sentiment_shift, toxicity_signal, repetition_signal
        )
        
        return {
            'article_id': article_id,
            'risk_level': risk_level,
            'escalation_score': round(escalation_score, 1),
            'signals': {
                'velocity': round(velocity_signal, 1),
                'sentiment_shift': round(sentiment_shift, 1),
                'toxicity': round(toxicity_signal, 1),
                'repetition': round(repetition_signal, 1)
            },
            'explanation': explanation,
            'detected_at': datetime.now()
        }
    
    def _calculate_velocity(self, comments):
        """Calculate comment velocity (recent vs overall rate)"""
        if len(comments) < 10:
            return 0
        
        now = datetime.now()
        recent_1h = sum(1 for c in comments if (now - c.comment_time).total_seconds() < 3600)
        recent_24h = sum(1 for c in comments if (now - c.comment_time).total_seconds() < 86400)
        
        if recent_24h == 0:
            return 0
        
        # Velocity ratio (normalized to 0-100)
        velocity_ratio = (recent_1h / recent_24h) * 24  # Expected vs actual
        return min(velocity_ratio * 10, 100)  # Scale to 0-100
    
    def _calculate_sentiment_shift(self, comments):
        """Calculate shift in sentiment (recent vs overall)"""
        if len(comments) < 10:
            return 0
        
        recent_comments = comments[-10:]
        
        # Calculate negative percentage
        recent_negative = sum(1 for c in recent_comments if c.sentiment_label == 'negative')
        overall_negative = sum(1 for c in comments if c.sentiment_label == 'negative')
        
        recent_pct = (recent_negative / len(recent_comments)) * 100
        overall_pct = (overall_negative / len(comments)) * 100
        
        # Return shift (positive means more negative recently)
        shift = recent_pct - overall_pct
        return max(0, shift * 2)  # Amplify and cap at 0
    
    def _calculate_toxicity(self, comments):
        """Calculate toxicity level in recent comments"""
        recent_comments = comments[-20:] if len(comments) > 20 else comments
        
        toxic_count = 0
        for comment in recent_comments:
            text_lower = comment.content.lower()
            if any(keyword in text_lower for keyword in self.toxic_keywords):
                toxic_count += 1
        
        toxicity_pct = (toxic_count / len(recent_comments)) * 100
        return toxicity_pct
    
    def _calculate_repetition(self, comments):
        """Calculate keyword repetition (echo chamber effect)"""
        recent_comments = comments[-15:] if len(comments) > 15 else comments
        
        # Extract all words
        all_words = []
        for comment in recent_comments:
            words = re.findall(r'\b\w+\b', comment.content.lower())
            all_words.extend([w for w in words if len(w) > 4])  # Only significant words
        
        if len(all_words) < 10:
            return 0
        
        # Calculate concentration of top words
        word_counts = Counter(all_words)
        top_5_count = sum(count for word, count in word_counts.most_common(5))
        concentration = (top_5_count / len(all_words)) * 100
        
        # High concentration indicates repetition
        return min(concentration * 2, 100)
    
    def _build_explanation(self, risk_level, score, velocity, sentiment, toxicity, repetition):
        """Build human-readable explanation"""
        parts = [f"Risk Level: {risk_level.replace('_', ' ').title()}"]
        parts.append(f"Overall Score: {score:.1f}/100")
        parts.append("")
        parts.append("Signal Breakdown:")
        
        if velocity > 50:
            parts.append(f"• Comment Velocity: {velocity:.1f}/100 - Recent spike detected")
        else:
            parts.append(f"• Comment Velocity: {velocity:.1f}/100 - Normal activity")
        
        if sentiment > 30:
            parts.append(f"• Sentiment Shift: {sentiment:.1f}/100 - Increasing negativity")
        else:
            parts.append(f"• Sentiment Shift: {sentiment:.1f}/100 - Stable sentiment")
        
        if toxicity > 30:
            parts.append(f"• Toxicity Level: {toxicity:.1f}/100 - Elevated toxic language")
        else:
            parts.append(f"• Toxicity Level: {toxicity:.1f}/100 - Low toxicity")
        
        if repetition > 50:
            parts.append(f"• Keyword Repetition: {repetition:.1f}/100 - Echo chamber forming")
        else:
            parts.append(f"• Keyword Repetition: {repetition:.1f}/100 - Diverse discussion")
        
        return "\n".join(parts)
    
    def _stable_result(self, article_id):
        """Return stable result for articles with few comments"""
        return {
            'article_id': article_id,
            'risk_level': 'stable',
            'escalation_score': 0,
            'signals': {'velocity': 0, 'sentiment_shift': 0, 'toxicity': 0, 'repetition': 0},
            'explanation': 'Insufficient data for escalation analysis (minimum 5 comments required)',
            'detected_at': datetime.now()
        }


class TrustAnalyzer:
    """Analyze reader trust/distrust in comments"""
    
    def __init__(self):
        self.trust_indicators = [
            'believe', 'credible', 'reliable', 'well-researched', 'fact-based',
            'trustworthy', 'accurate', 'verified', 'evidence', 'proof',
            'legitimate', 'authentic', 'valid', 'sound', 'solid'
        ]
        
        self.distrust_indicators = [
            'fake', 'lie', 'lies', 'propaganda', 'biased', 'misleading', 'doubt',
            'suspicious', 'agenda', 'manipulation', 'false', 'hoax',
            'don\'t believe', 'can\'t trust', 'question this', 'skeptical',
            'fabricated', 'invented', 'made up', 'conspiracy', 'cover-up'
        ]
    
    def analyze(self, comments):
        """
        Analyze trust signals in comments
        Returns: dict with trust_label, percentage, examples
        """
        if len(comments) < 3:
            return self._neutral_result()
        
        trust_count = 0
        distrust_count = 0
        trust_examples = []
        distrust_examples = []
        
        for comment in comments:
            text_lower = comment.content.lower()
            
            # Check for trust indicators
            trust_found = [word for word in self.trust_indicators if word in text_lower]
            if trust_found:
                trust_count += len(trust_found)
                if len(trust_examples) < 3:
                    trust_examples.append({
                        'text': comment.content[:150],
                        'author': comment.author_name,
                        'keywords': trust_found[:2]
                    })
            
            # Check for distrust indicators
            distrust_found = [word for word in self.distrust_indicators if word in text_lower]
            if distrust_found:
                distrust_count += len(distrust_found)
                if len(distrust_examples) < 3:
                    distrust_examples.append({
                        'text': comment.content[:150],
                        'author': comment.author_name,
                        'keywords': distrust_found[:2]
                    })
        
        # Calculate trust percentage
        total_signals = trust_count + distrust_count
        
        if total_signals == 0:
            return self._neutral_result()
        
        trust_percentage = (trust_count / total_signals) * 100
        
        # Classify trust level
        if trust_percentage >= 60:
            trust_label = 'high_trust'
        elif trust_percentage >= 40:
            trust_label = 'mixed_trust'
        else:
            trust_label = 'low_trust'
        
        return {
            'trust_label': trust_label,
            'trust_percentage': round(trust_percentage, 1),
            'trust_signal_count': trust_count,
            'distrust_signal_count': distrust_count,
            'examples': {
                'trust': trust_examples,
                'distrust': distrust_examples
            },
            'analyzed_at': datetime.now()
        }
    
    def _neutral_result(self):
        """Return neutral result for insufficient data"""
        return {
            'trust_label': 'neutral',
            'trust_percentage': 50.0,
            'trust_signal_count': 0,
            'distrust_signal_count': 0,
            'examples': {'trust': [], 'distrust': []},
            'analyzed_at': datetime.now()
        }
