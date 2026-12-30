import unittest
from bridge import snapshot
from validate import validate, Invalid

class RolesRegression(unittest.TestCase):
    def setUp(self):
        self.roles=[{"id":"P","name":"PARTNERS RENAMED"},{"id":"H","name":"HELPERS RENAMED"},{"id":"V","name":"VOICE RENAMED"}]
        self.rows=[
            {"user":{"id":"1","username":"Cuenta Uno","global_name":"Nombre global"},"nick":"Alias de prueba","roles":["P","V"]},
            {"user":{"id":"2","username":"Cuenta Dos","global_name":"Global Dos"},"roles":["H"]},
            {"user":{"id":"3","username":"Cuenta Tres"},"roles":["V"]},
            {"user":{"id":"4","username":""},"roles":[]},
            {"user":{"id":"5","username":"BOT FICTICIO","bot":True},"roles":["P","H"]},
            {"user":{"id":"6","username":"PENDIENTE FICTICIO"},"pending":True,"roles":["V"]},
            {"user":{"id":"7","username":"Control\u202e oculto"},"roles":["P"]}
        ]
    def fetch(self, path):
        if path.endswith("/roles"): return self.roles
        return self.rows
    def test_id_mapping_and_priority(self):
        data=snapshot(self.fetch,"G","P","H","V")
        self.assertEqual(data,{"partners":["Alias de prueba","Control oculto"],"helpers":["Global Dos"],"voiceActors":["Alias de prueba","Cuenta Tres"]})
        self.assertEqual(validate(data),data)
    def test_roles_removed_empty_and_still_other_role(self):
        self.rows[0]["roles"]=["V"]
        self.rows[1]["roles"]=[]
        self.rows[-1]["roles"]=[]
        data=snapshot(self.fetch,"G","P","H","V")
        self.assertEqual(data,{"partners":[],"helpers":[],"voiceActors":["Alias de prueba","Cuenta Tres"]})
    def test_invalid_role_ids_reject_snapshot(self):
        with self.assertRaises(RuntimeError):snapshot(self.fetch,"G","P","NO","V")
        with self.assertRaises(RuntimeError):snapshot(self.fetch,"G","P","P","V")
    def test_schema_never_allows_id_or_token(self):
        for obj in [
            {"partners":["A"],"helpers":[],"voiceActors":[],"userId":"123"},
            {"partners":[{"name":"A","id":"123"}],"helpers":[],"voiceActors":[]},
            {"partners":["fake-token-fixture"],"helpers":[],"voiceActors":[]},
        ]:
            with self.assertRaises(Invalid):validate(obj,("fake-token-fixture",))
if __name__=="__main__":unittest.main()

