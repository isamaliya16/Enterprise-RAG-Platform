import test from "node:test";
import assert from "node:assert/strict";
import { selectedUploadDepartmentId } from "../src/services/uploadDepartment.js";

const departments = [{ id: 7, name: "Operations" }, { id: 12, name: "Finance" }];

test("accepts a selected department from the loaded list", () => {
  assert.equal(selectedUploadDepartmentId("7", departments), 7);
});

test("rejects missing, zero and unknown selections", () => {
  for (const value of ["", "0", "12.5", "99", "invalid"]) {
    assert.equal(selectedUploadDepartmentId(value, departments), null);
  }
  assert.equal(selectedUploadDepartmentId("7", []), null);
});
