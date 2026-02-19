@app.post("/api/v1/articles/scrape")
async def scrape_article_url(request: URLRequest):
    """Scrape article and comments from URL"""
    db = SessionLocal()
    
    try:
        # Validate URL
        if not article_scraper.is_supported_url(request.url):
            raise HTTPException(
                400, 
                f"URL not supported. Supported sites: {', '.join(article_scraper.SUPPORTED_DOMAINS.values())}"
            )
        
        # Scrape article and comments
        print(f"Scraping article from: {request.url}")
        scraped_data = article_scraper.scrape_article(request.url)
        
        # Check if article already exists
        existing_article = db.query(Article).filter_by(url=request.url).first()
        if existing_article:
            # Delete existing data
            db.query(Comment).filter_by(article_id=existing_article.id).delete()
            db.query(EscalationAlert).filter_by(article_id=existing_article.id).delete()
            db.query(TrustAnalysis).filter_by(article_id=existing_article.id).delete()
            db.query(QualityAnalysis).filter_by(article_id=existing_article.id).delete()
            db.delete(existing_article)
            db.commit()
        
        # Create article
        article = Article(
            title=scraped_data['article']['title'],
            url=request.url,
            category=scraped_data['article']['category'],
            publish_time=scraped_data['article']['publish_time'],
            total_comments=scraped_data['total_comments']
        )
        db.add(article)
        db.flush()
        
        print(f"Created article: {article.title} (ID: {article.id})")
        
        # Process and store comments
        valid_comments = 0
        for comment_data in scraped_data['comments']:
            # Analyze sentiment
            sentiment = sentiment_analyzer.analyze(comment_data['content'])
            
            # Create comment
            comment = Comment(
                article_id=article.id,
                content=comment_data['content'],
                author_name=comment_data['author'],
                comment_time=comment_data['timestamp'],
                sentiment_label=sentiment['label'],
                sentiment_score=sentiment['score']
            )
            db.add(comment)
            valid_comments += 1
        
        db.commit()
        print(f"Stored {valid_comments} comments")
        
        # Run advanced analyses
        comments = db.query(Comment).filter_by(article_id=article.id).all()
        
        if len(comments) >= 3:
            print("Running advanced analyses...")
            
            # 1. Escalation Detection
            try:
                escalation = escalation_detector.detect(article.id, comments)
                alert = EscalationAlert(
                    article_id=article.id,
                    risk_level=escalation['risk_level'],
                    escalation_score=escalation['escalation_score'],
                    signals=json.dumps(escalation['signals']),
                    explanation=escalation['explanation']
                )
                db.add(alert)
                print(f"Escalation: {escalation['risk_level']}")
            except Exception as e:
                print(f"Escalation detection failed: {e}")
            
            # 2. Trust Analysis
            try:
                trust = trust_analyzer.analyze(comments)
                trust_record = TrustAnalysis(
                    article_id=article.id,
                    trust_label=trust['trust_label'],
                    trust_percentage=trust['trust_percentage'],
                    trust_signal_count=trust['trust_signal_count'],
                    distrust_signal_count=trust['distrust_signal_count'],
                    examples=json.dumps(trust['examples'])
                )
                db.add(trust_record)
                print(f"Trust: {trust['trust_label']} ({trust['trust_percentage']}%)")
            except Exception as e:
                print(f"Trust analysis failed: {e}")
            
            # 3. Quality Analysis
            try:
                quality_result = quality_analyzer.analyze_batch(comments, article.title)
                quality_record = QualityAnalysis(
                    article_id=article.id,
                    total_comments=quality_result['total_comments'],
                    high_quality_count=quality_result['distribution']['high'],
                    medium_quality_count=quality_result['distribution']['medium'],
                    low_quality_count=quality_result['distribution']['low'],
                    high_quality_pct=quality_result['distribution']['high_pct'],
                    medium_quality_pct=quality_result['distribution']['medium_pct'],
                    low_quality_pct=quality_result['distribution']['low_pct'],
                    avg_quality_score=quality_result['average_scores']['quality'],
                    avg_civility_score=quality_result['average_scores']['civility'],
                    avg_depth_score=quality_result['average_scores']['depth'],
                    editors_picks_count=quality_result['editors_picks_count'],
                    top_comments=json.dumps([c['comment_id'] for c in quality_result['top_comments']]),
                    flagged_comments=json.dumps([c['comment_id'] for c in quality_result['flagged_comments']])
                )
                db.add(quality_record)
                print("Quality analysis complete")
            except Exception as e:
                print(f"Quality analysis failed: {e}")
            
            db.commit()
            print("All analyses complete!")
        
        return {
            "status": "success",
            "article_id": article.id,
            "article_title": article.title,
            "total_comments": valid_comments,
            "message": f"Successfully scraped and analyzed article with {valid_comments} comments"
        }
    
    except ValueError as e:
        db.rollback()
        raise HTTPException(400, str(e))
    except Exception as e:
        db.rollback()
        print(f"Scraping error: {str(e)}")
        raise HTTPException(500, f"Failed to scrape article: {str(e)}")
    finally:
        db.close()
