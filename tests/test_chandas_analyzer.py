import pytest
from services.chandas_analyzer import ChandasAnalyzer

def test_anushtubh_verified_verse():
    """Test 12: Chandas analyzer returns documented result for verified test examples."""
    gita_2_47 = "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन ।\nमा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥"
    res = ChandasAnalyzer.analyze(gita_2_47)

    assert res['success'] is True
    assert res['total_syllables'] == 32
    assert "Anushtubh" in res['meter_name']
    assert res['status'] == "Rule-based result"
    assert len(res['padas']) == 4
    for pada in res['padas']:
        assert pada['syllable_count'] == 8

def test_hitopadesha_verse():
    hitopadesha = "विद्या ददाति विनयं विनयाद्याति पात्रताम् ।\nपात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥"
    res = ChandasAnalyzer.analyze(hitopadesha)

    assert res['success'] is True
    assert res['total_syllables'] == 32
    assert "Anushtubh" in res['meter_name']
    assert len(res['padas']) == 4
    for pada in res['padas']:
        assert pada['syllable_count'] == 8

def test_syllable_weight_rules():
    """Verify specific Pingala prosodic weight classification rules."""
    # 1. Short vowel -> Laghu
    sylls_short = ChandasAnalyzer.extract_syllables("नर")
    classified_short = ChandasAnalyzer.classify_syllables(sylls_short)
    assert classified_short[0]['weight'] == 'Laghu'

    # 2. Long vowel -> Guru
    sylls_long = ChandasAnalyzer.extract_syllables("देवा")
    classified_long = ChandasAnalyzer.classify_syllables(sylls_long)
    assert classified_long[0]['weight'] == 'Guru'
    assert classified_long[1]['weight'] == 'Guru'

    # 3. Short vowel followed by conjunct consonant -> Guru
    sylls_conj = ChandasAnalyzer.extract_syllables("विद्या")
    classified_conj = ChandasAnalyzer.classify_syllables(sylls_conj)
    # 'वि' has short 'i', but is followed by 'द्या' (d+y) -> must be Guru
    assert classified_conj[0]['weight'] == 'Guru'
    assert "संयोगपर" in classified_conj[0]['rule_applied'] or "conjunct" in classified_conj[0]['rule_applied'].lower()

    # 4. Short vowel with anusvara -> Guru
    sylls_anusvara = ChandasAnalyzer.extract_syllables("सङ्ग")
    classified_anusvara = ChandasAnalyzer.classify_syllables(sylls_anusvara)
    assert classified_anusvara[0]['weight'] == 'Guru'

def test_unsupported_input_reports_uncertainty():
    """Test 13: Chandas analyzer reports uncertainty for unsupported input."""
    # Short arbitrary fragment
    fragment = "सत्यमेव जयते"
    res = ChandasAnalyzer.analyze(fragment)
    assert res['success'] is True
    assert res['status'] == "Partial analysis" or res['status'] == "Unable to determine reliably"
    assert res['meter_name'] == "Unknown / Irregular"

def test_empty_input_handling():
    res = ChandasAnalyzer.analyze("")
    assert res['success'] is False
    assert res['total_syllables'] == 0
    assert "empty" in res['explanation'].lower()
