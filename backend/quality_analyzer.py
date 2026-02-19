"""
Comment Quality Analyzer
Evaluates comment quality based on multiple dimensions:
- Length & Structure
- Vocabulary Richness
- Civility & Tone
- Relevance & Depth
- Argument Quality
"""

import re
from collections import Counter
from textstat import flesch_reading_ease, lexicon_count
import numpy as np


class CommentQualityAnalyzer:
    """Analyze and score comment quality on multiple dimensions"""
    
    def __init__(self):
        # Uncivil/toxic keywords
        self.uncivil_keywords = [
            'stupid', 'idiot', 'moron', 'dumb', 'garbage', 'trash', 'pathetic',
            'ridiculous', 'absurd', 'nonsense', 'joke', 'laughable', 'clown',
            'hate', 'disgusting', 'awful', 'terrible', 'worst', 'horrible'
        ]
        
        # Constructive indicators
        self.constructive_indicators = [
            'however', 'although', 'consider', 'suggest', 'propose', 'perhaps',
            'evidence', 'data', 'research', 'study', 'according to', 'based on',
            'in my opinion', 'i think', 'it seems', 'could be', 'might be',
            'on the other hand', 'alternatively', 'furthermore', 'moreover'
        ]
        
        # Question words (engagement indicators)
        self.question_words = ['what', 'why', 'how', 'when', 'where', 'who', 'which']
        
    def analyze(self, comment, article_title=""):
        """
        Analyze a single comment and return quality metrics
        
        Args:
            comment: Comment object with 'content' and 'sentiment_label'
            article_title: Optional article title for relevance checking
            
        Returns:
            dict with quality_score, category, signals, and explanation
        """
        content = comment.content
        
        # Calculate individual quality signals
        length_score = self._score_length(content)
        structure_score = self._score_structure(content)
        vocabulary_score = self._score_vocabulary(content)
        civility_score = self._score_civility(content)
        depth_score = self._score_depth(content)
        relevance_score = self._score_relevance(content, article_title)
        
        # Weighted composite score (0-100)
        quality_score = (
            length_score * 0.15 +
            structure_score * 0.15 +
            vocabulary_score * 0.20 +
            civility_score * 0.25 +
            depth_score * 0.15 +
            relevance_score * 0.10
        )
        
        # Classify quality category
        if quality_score >= 70:
            category = 'high_quality'
            label = 'High Quality'
        elif quality_score >= 40:
            category = 'medium_quality'
            label = 'Medium Quality'
        else:
            category = 'low_quality'
            label = 'Low Quality'
        
        # Build explanation
        explanation = self._build_explanation(
            quality_score, length_score, structure_score, vocabulary_score,
            civility_score, depth_score, relevance_score
        )
        
        # Determine if this should be an "Editor's Pick"
        editors_pick = (
            quality_score >= 80 and
            civility_score >= 80 and
            depth_score >= 70
        )
        
        return {
            'quality_score': round(quality_score, 1),
            'category': category,
            'label': label,
            'editors_pick': editors_pick,
            'signals': {
                'length': round(length_score, 1),
                'structure': round(structure_score, 1),
                'vocabulary': round(vocabulary_score, 1),
                'civility': round(civility_score, 1),
                'depth': round(depth_score, 1),
                'relevance': round(relevance_score, 1)
            },
            'explanation': explanation
        }
    
    def _score_length(self, content):
        """Score based on appropriate length (not too short, not too long)"""
        word_count = len(content.split())
        
        if word_count < 5:
            return 20  # Too short
        elif word_count < 10:
            return 50  # Short but acceptable
        elif word_count <= 100:
            return 100  # Ideal length
        elif word_count <= 200:
            return 85  # Longer but still good
        else:
            return 60  # Too long, might be rambling
    
    def _score_structure(self, content):
        """Score based on sentence structure and punctuation"""
        # Count sentences
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentence_count = len(sentences)
        
        # Check for proper capitalization
        has_capitals = any(c.isupper() for c in content)
        
        # Check for punctuation
        has_punctuation = any(p in content for p in '.!?,;:')
        
        score = 50  # Base score
        
        if sentence_count >= 2:
            score += 25  # Multiple sentences
        if has_capitals:
            score += 15  # Proper capitalization
        if has_punctuation:
            score += 10  # Uses punctuation
        
        return min(score, 100)
    
    def _score_vocabulary(self, content):
        """Score based on vocabulary richness and readability"""
        words = re.findall(r'\b\w+\b', content.lower())
        
        if len(words) < 5:
            return 30
        
        # Lexical diversity (unique words / total words)
        unique_words = len(set(words))
        diversity = unique_words / len(words)
        
        # Word length (longer words = more sophisticated)
        avg_word_length = np.mean([len(w) for w in words])
        
        # Combine metrics
        diversity_score = min(diversity * 150, 60)  # Max 60 points
        length_score = min((avg_word_length - 3) * 10, 40)  # Max 40 points
        
        return max(min(diversity_score + length_score, 100), 20)
    
    def _score_civility(self, content):
        """Score based on civil, respectful tone"""
        content_lower = content.lower()
        
        # Check for uncivil language
        uncivil_count = sum(1 for word in self.uncivil_keywords if word in content_lower)
        
        # Check for ALL CAPS (shouting)
        words = content.split()
        caps_count = sum(1 for w in words if w.isupper() and len(w) > 2)
        caps_ratio = caps_count / max(len(words), 1)
        
        # Check for excessive punctuation (!!!, ???)
        excessive_punct = len(re.findall(r'[!?]{2,}', content))
        
        # Calculate civility score
        score = 100
        score -= uncivil_count * 20  # -20 per uncivil word
        score -= caps_ratio * 30  # Penalty for shouting
        score -= excessive_punct * 10  # Penalty for excessive punctuation
        
        return max(score, 0)
    
    def _score_depth(self, content):
        """Score based on argument depth and constructiveness"""
        content_lower = content.lower()
        
        # Check for constructive indicators
        constructive_count = sum(1 for phrase in self.constructive_indicators 
                                if phrase in content_lower)
        
        # Check for questions (engagement)
        question_count = content.count('?')
        
        # Check for reasoning words
        reasoning_words = ['because', 'therefore', 'thus', 'since', 'as a result', 
                          'consequently', 'due to', 'given that']
        reasoning_count = sum(1 for word in reasoning_words if word in content_lower)
        
        # Check for examples/evidence
        evidence_words = ['for example', 'for instance', 'such as', 'like', 
                         'specifically', 'in particular']
        evidence_count = sum(1 for phrase in evidence_words if phrase in content_lower)
        
        # Calculate depth score
        score = 40  # Base score
        score += min(constructive_count * 15, 30)  # Max 30 points
        score += min(question_count * 10, 15)  # Max 15 points
        score += min(reasoning_count * 10, 15)  # Max 15 points
        score += min(evidence_count * 10, 10)  # Max 10 points
        
        return min(score, 100)
    
    def _score_relevance(self, content, article_title):
        """Score based on relevance to article (basic keyword matching)"""
        if not article_title:
            return 50  # Neutral if no article title provided
        
        content_lower = content.lower()
        title_lower = article_title.lower()
        
        # Extract keywords from title (words > 3 chars)
        title_keywords = [w for w in re.findall(r'\b\w+\b', title_lower) if len(w) > 3]
        
        if not title_keywords:
            return 50
        
        # Count how many title keywords appear in comment
        matches = sum(1 for keyword in title_keywords if keyword in content_lower)
        match_ratio = matches / len(title_keywords)
        
        # Score based on match ratio
        score = 50 + (match_ratio * 50)  # 50-100 range
        
        return min(score, 100)
    
    def _build_explanation(self, overall, length, structure, vocabulary, 
                          civility, depth, relevance):
        """Build human-readable explanation of quality score"""
        parts = [f"Overall Quality: {overall:.1f}/100"]
        parts.append("")
        parts.append("Quality Breakdown:")
        
        # Length
        if length >= 80:
            parts.append(f"✓ Length: {length:.0f}/100 - Appropriate length")
        elif length >= 50:
            parts.append(f"• Length: {length:.0f}/100 - Acceptable length")
        else:
            parts.append(f"✗ Length: {length:.0f}/100 - Too short or too long")
        
        # Structure
        if structure >= 80:
            parts.append(f"✓ Structure: {structure:.0f}/100 - Well-structured")
        elif structure >= 50:
            parts.append(f"• Structure: {structure:.0f}/100 - Basic structure")
        else:
            parts.append(f"✗ Structure: {structure:.0f}/100 - Poor structure")
        
        # Vocabulary
        if vocabulary >= 70:
            parts.append(f"✓ Vocabulary: {vocabulary:.0f}/100 - Rich vocabulary")
        elif vocabulary >= 40:
            parts.append(f"• Vocabulary: {vocabulary:.0f}/100 - Adequate vocabulary")
        else:
            parts.append(f"✗ Vocabulary: {vocabulary:.0f}/100 - Limited vocabulary")
        
        # Civility
        if civility >= 80:
            parts.append(f"✓ Civility: {civility:.0f}/100 - Respectful tone")
        elif civility >= 50:
            parts.append(f"• Civility: {civility:.0f}/100 - Mostly civil")
        else:
            parts.append(f"✗ Civility: {civility:.0f}/100 - Uncivil language detected")
        
        # Depth
        if depth >= 70:
            parts.append(f"✓ Depth: {depth:.0f}/100 - Thoughtful and constructive")
        elif depth >= 40:
            parts.append(f"• Depth: {depth:.0f}/100 - Some reasoning present")
        else:
            parts.append(f"✗ Depth: {depth:.0f}/100 - Lacks depth or reasoning")
        
        # Relevance
        if relevance >= 70:
            parts.append(f"✓ Relevance: {relevance:.0f}/100 - On-topic")
        elif relevance >= 40:
            parts.append(f"• Relevance: {relevance:.0f}/100 - Somewhat relevant")
        else:
            parts.append(f"✗ Relevance: {relevance:.0f}/100 - May be off-topic")
        
        return "\n".join(parts)
    
    def analyze_batch(self, comments, article_title=""):
        """
        Analyze multiple comments and return aggregate statistics
        
        Returns:
            dict with distribution, top comments, flagged comments, stats
        """
        if not comments:
            return self._empty_batch_result()
        
        results = []
        for comment in comments:
            quality_data = self.analyze(comment, article_title)
            results.append({
                'comment_id': comment.id,
                'comment_content': comment.content[:200],  # Truncate for display
                'author': comment.author_name,
                'quality_data': quality_data
            })
        
        # Calculate distribution
        high_count = sum(1 for r in results if r['quality_data']['category'] == 'high_quality')
        medium_count = sum(1 for r in results if r['quality_data']['category'] == 'medium_quality')
        low_count = sum(1 for r in results if r['quality_data']['category'] == 'low_quality')
        
        total = len(results)
        distribution = {
            'high': high_count,
            'medium': medium_count,
            'low': low_count,
            'high_pct': round((high_count / total) * 100, 1) if total > 0 else 0,
            'medium_pct': round((medium_count / total) * 100, 1) if total > 0 else 0,
            'low_pct': round((low_count / total) * 100, 1) if total > 0 else 0
        }
        
        # Get top quality comments (Editor's Picks)
        sorted_results = sorted(results, 
                              key=lambda x: x['quality_data']['quality_score'], 
                              reverse=True)
        top_comments = sorted_results[:5]
        
        # Get flagged low-quality comments
        flagged_comments = [r for r in results if r['quality_data']['quality_score'] < 30][:5]
        
        # Calculate average scores
        avg_quality = np.mean([r['quality_data']['quality_score'] for r in results])
        avg_civility = np.mean([r['quality_data']['signals']['civility'] for r in results])
        avg_depth = np.mean([r['quality_data']['signals']['depth'] for r in results])
        
        return {
            'total_comments': total,
            'distribution': distribution,
            'top_comments': top_comments,
            'flagged_comments': flagged_comments,
            'average_scores': {
                'quality': round(avg_quality, 1),
                'civility': round(avg_civility, 1),
                'depth': round(avg_depth, 1)
            },
            'editors_picks_count': sum(1 for r in results if r['quality_data']['editors_pick'])
        }
    
    def _empty_batch_result(self):
        """Return empty result for no comments"""
        return {
            'total_comments': 0,
            'distribution': {
                'high': 0, 'medium': 0, 'low': 0,
                'high_pct': 0, 'medium_pct': 0, 'low_pct': 0
            },
            'top_comments': [],
            'flagged_comments': [],
            'average_scores': {'quality': 0, 'civility': 0, 'depth': 0},
            'editors_picks_count': 0
        }
