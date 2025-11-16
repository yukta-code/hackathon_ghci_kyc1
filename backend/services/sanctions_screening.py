import httpx
from fuzzywuzzy import fuzz
from typing import Dict, List, Optional
import logging
import os

logger = logging.getLogger(__name__)


class SanctionsScreeningService:
    """
    AML/PEP screening integration with:
    - OpenSanctions API
    - ComplyAdvantage API
    - Fuzzy matching for name variations
    """
    
    def __init__(self):
        self.opensanctions_api_key = os.getenv('OPENSANCTIONS_API_KEY')
        self.complyadvantage_api_key = os.getenv('COMPLYADVANTAGE_API_KEY')
        
        self.opensanctions_url = 'https://api.opensanctions.org/search/default'
        self.complyadvantage_url = 'https://api.complyadvantage.com/searches'
        
        # Fuzzy matching threshold (0-100)
        self.fuzzy_threshold = 85
        
        logger.info("SanctionsScreeningService initialized")
    
    async def screen_individual(
        self,
        name: str,
        dob: Optional[str] = None,
        nationality: Optional[str] = None,
        document_number: Optional[str] = None
    ) -> Dict:
        """
        Screen individual against sanctions and PEP lists
        
        Args:
            name: Full name of individual
            dob: Date of birth (YYYY-MM-DD)
            nationality: Nationality
            document_number: ID/Passport number
            
        Returns:
            Screening results
        """
        try:
            results = {
                'screened_name': name,
                'has_matches': False,
                'total_matches': 0,
                'matches': [],
                'sources': []
            }
            
            # Screen with OpenSanctions
            if self.opensanctions_api_key:
                opensanctions_results = await self._screen_opensanctions(name, dob, nationality)
                results['matches'].extend(opensanctions_results)
                if opensanctions_results:
                    results['sources'].append('OpenSanctions')
            
            # Screen with ComplyAdvantage
            if self.complyadvantage_api_key:
                complyadvantage_results = await self._screen_complyadvantage(name, dob, nationality)
                results['matches'].extend(complyadvantage_results)
                if complyadvantage_results:
                    results['sources'].append('ComplyAdvantage')
            
            # Apply fuzzy matching to reduce false positives
            filtered_matches = self._filter_matches_fuzzy(name, results['matches'])
            
            results['matches'] = filtered_matches
            results['total_matches'] = len(filtered_matches)
            results['has_matches'] = len(filtered_matches) > 0
            
            # Calculate risk level
            results['risk_level'] = self._calculate_sanctions_risk(filtered_matches)
            results['confidence'] = self._calculate_match_confidence(filtered_matches)
            
            logger.info(f"Sanctions screening for '{name}': {results['total_matches']} matches found")
            
            return results
            
        except Exception as e:
            logger.error(f"Sanctions screening error: {str(e)}")
            return {
                'screened_name': name,
                'has_matches': False,
                'error': str(e),
                'risk_level': 'UNKNOWN',
                'confidence': 0.0
            }
    
    async def _screen_opensanctions(
        self,
        name: str,
        dob: Optional[str],
        nationality: Optional[str]
    ) -> List[Dict]:
        """
        Screen against OpenSanctions database
        
        Returns:
            List of matches
        """
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    'q': name,
                    'limit': 10
                }
                
                if dob:
                    params['birth_date'] = dob
                
                if nationality:
                    params['country'] = nationality
                
                headers = {
                    'Authorization': f'Bearer {self.opensanctions_api_key}'
                }
                
                response = await client.get(
                    self.opensanctions_url,
                    params=params,
                    headers=headers,
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    logger.warning(f"OpenSanctions API error: {response.status_code}")
                    return []
                
                data = response.json()
                matches = []
                
                for result in data.get('results', []):
                    match = {
                        'source': 'OpenSanctions',
                        'name': result.get('caption', ''),
                        'match_score': result.get('score', 0),
                        'categories': result.get('schema', []),
                        'countries': result.get('countries', []),
                        'datasets': result.get('datasets', []),
                        'entity_id': result.get('id', ''),
                        'details': result
                    }
                    matches.append(match)
                
                return matches
                
        except Exception as e:
            logger.error(f"OpenSanctions screening error: {str(e)}")
            return []
    
    async def _screen_complyadvantage(
        self,
        name: str,
        dob: Optional[str],
        nationality: Optional[str]
    ) -> List[Dict]:
        """
        Screen against ComplyAdvantage database
        
        Returns:
            List of matches
        """
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    'search_term': name,
                    'client_ref': f'kyc_{hash(name)}',
                    'search_profile': 'individual',
                    'fuzziness': 0.8
                }
                
                if dob:
                    payload['birth_year'] = dob.split('-')[0]
                
                if nationality:
                    payload['country_codes'] = [nationality]
                
                headers = {
                    'Authorization': f'Bearer {self.complyadvantage_api_key}',
                    'Content-Type': 'application/json'
                }
                
                response = await client.post(
                    self.complyadvantage_url,
                    json=payload,
                    headers=headers,
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    logger.warning(f"ComplyAdvantage API error: {response.status_code}")
                    return []
                
                data = response.json()
                matches = []
                
                for hit in data.get('data', {}).get('hits', []):
                    match = {
                        'source': 'ComplyAdvantage',
                        'name': hit.get('name', ''),
                        'match_score': hit.get('match_score', 0),
                        'categories': hit.get('types', []),
                        'countries': hit.get('countries', []),
                        'entity_id': hit.get('id', ''),
                        'risk_level': hit.get('risk_level', ''),
                        'details': hit
                    }
                    matches.append(match)
                
                return matches
                
        except Exception as e:
            logger.error(f"ComplyAdvantage screening error: {str(e)}")
            return []
    
    def _filter_matches_fuzzy(self, query_name: str, matches: List[Dict]) -> List[Dict]:
        """
        Filter matches using fuzzy string matching
        Handles spelling variations and transliterations
        
        Args:
            query_name: Original query name
            matches: List of potential matches
            
        Returns:
            Filtered list of matches above threshold
        """
        filtered = []
        
        for match in matches:
            match_name = match.get('name', '')
            
            # Calculate multiple fuzzy scores
            ratio = fuzz.ratio(query_name.lower(), match_name.lower())
            partial_ratio = fuzz.partial_ratio(query_name.lower(), match_name.lower())
            token_sort_ratio = fuzz.token_sort_ratio(query_name.lower(), match_name.lower())
            token_set_ratio = fuzz.token_set_ratio(query_name.lower(), match_name.lower())
            
            # Use maximum score
            max_score = max(ratio, partial_ratio, token_sort_ratio, token_set_ratio)
            
            # Add fuzzy score to match
            match['fuzzy_score'] = max_score
            match['fuzzy_details'] = {
                'ratio': ratio,
                'partial_ratio': partial_ratio,
                'token_sort': token_sort_ratio,
                'token_set': token_set_ratio
            }
            
            # Filter by threshold
            if max_score >= self.fuzzy_threshold:
                filtered.append(match)
                logger.debug(f"Match accepted: '{match_name}' (score: {max_score})")
            else:
                logger.debug(f"Match rejected: '{match_name}' (score: {max_score})")
        
        return filtered
    
    def _calculate_sanctions_risk(self, matches: List[Dict]) -> str:
        """
        Calculate overall risk level based on matches
        
        Returns:
            'LOW', 'MEDIUM', 'HIGH', or 'CRITICAL'
        """
        if not matches:
            return 'LOW'
        
        # Check for high-risk categories
        high_risk_categories = ['sanction', 'pep', 'wanted', 'terrorism']
        
        for match in matches:
            categories = match.get('categories', [])
            match_score = match.get('fuzzy_score', 0)
            
            # High match score + high-risk category = CRITICAL
            if match_score >= 95 and any(cat.lower() in categories for cat in high_risk_categories):
                return 'CRITICAL'
        
        # Multiple matches or high scores = HIGH
        if len(matches) >= 3 or any(m.get('fuzzy_score', 0) >= 95 for m in matches):
            return 'HIGH'
        
        # Some matches with medium scores = MEDIUM
        if any(m.get('fuzzy_score', 0) >= 90 for m in matches):
            return 'MEDIUM'
        
        return 'LOW'
    
    def _calculate_match_confidence(self, matches: List[Dict]) -> float:
        """
        Calculate confidence in the match results
        
        Returns:
            Confidence score (0-1)
        """
        if not matches:
            return 1.0  # High confidence in no matches
        
        # Average fuzzy score
        avg_score = sum(m.get('fuzzy_score', 0) for m in matches) / len(matches)
        
        # Normalize to 0-1
        confidence = avg_score / 100
        
        return round(confidence, 4)
    
    def format_screening_report(self, screening_results: Dict) -> str:
        """
        Format screening results into human-readable report
        
        Args:
            screening_results: Results from screen_individual
            
        Returns:
            Formatted report string
        """
        report = []
        report.append(f"=== SANCTIONS SCREENING REPORT ===")
        report.append(f"Name: {screening_results['screened_name']}")
        report.append(f"Total Matches: {screening_results['total_matches']}")
        report.append(f"Risk Level: {screening_results.get('risk_level', 'UNKNOWN')}")
        report.append(f"Sources Checked: {', '.join(screening_results.get('sources', []))}")
        report.append("")
        
        if screening_results['has_matches']:
            report.append("MATCHES FOUND:")
            for i, match in enumerate(screening_results['matches'], 1):
                report.append(f"\n{i}. {match['name']}")
                report.append(f"   Source: {match['source']}")
                report.append(f"   Match Score: {match.get('fuzzy_score', 0)}%")
                report.append(f"   Categories: {', '.join(match.get('categories', []))}")
                report.append(f"   Countries: {', '.join(match.get('countries', []))}")
        else:
            report.append("No matches found - CLEAR")
        
        return "\n".join(report)


# Singleton instance
_sanctions_service_instance = None

def get_sanctions_screening_service() -> SanctionsScreeningService:
    """Get or create SanctionsScreeningService singleton instance"""
    global _sanctions_service_instance
    if _sanctions_service_instance is None:
        _sanctions_service_instance = SanctionsScreeningService()
    return _sanctions_service_instance
