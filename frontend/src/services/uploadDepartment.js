export function selectedUploadDepartmentId(value, departments) {
  const id = Number(value);
  if (!value || !Number.isSafeInteger(id) || id <= 0) return null;
  return departments.some((department) => department.id === id) ? id : null;
}
