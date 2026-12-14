"""Offline integration smoke test; no provider requests or credentials."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import database
from services import ai_service
from services.project_service import create_project
from services.analysis_integration_service import run_requirement_analysis
from services.requirement_service import list_requirements

class AIIntegrationTest(unittest.TestCase):
    def test_live_and_invalid(self):
        with TemporaryDirectory() as folder, patch.object(database, 'DATABASE_PATH', Path(folder)/'test.db'):
            database.init_db(); database.migrate_db(); database.migrate_db_v2(); database.migrate_db_v3()
            request = 'Build a homepage.'
            project = create_project('Test', 'Web', request)
            output = {k: [] for k in ('requirements','ambiguities','clarification_questions','acceptance_criteria','evidence_guidance','related_scenarios','analysis_notes')}
            output['requirements'] = [{'title':'Homepage','description':'Build a homepage','source_quote':request,'requirement_type':'functional','priority':'Medium'}]
            with patch.object(ai_service,'AI_PROVIDER','ollama'), patch.object(ai_service,'request_model',return_value=output):
                result = run_requirement_analysis(project['id'], request)
            self.assertEqual(result['requirements'][0]['source'], request)
            self.assertEqual(len(list_requirements(project['id'])),1)
            output['requirements'][0]['source_quote']='Invented'
            with self.assertRaises(ValueError): ai_service.validate_analysis_output(output,request)
            project2 = create_project('Test2','Web',request)
            with patch.object(ai_service,'AI_PROVIDER','ollama'), patch.object(ai_service,'request_model',side_effect=ValueError('invalid')):
                with self.assertRaises(ai_service.AIUnavailableError): run_requirement_analysis(project2['id'],request)
            self.assertEqual(list_requirements(project2['id']),[])

if __name__ == '__main__': unittest.main()
