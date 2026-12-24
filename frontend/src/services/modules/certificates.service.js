import { API_BASE_URL, getAuthHeaders } from "../api";

async function parseResponse(response) {
  const text = await response.text();

  let data = {};

  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text || "Unexpected server response." };
  }

  if (!response.ok) {
    throw data;
  }

  return data;
}

// Get certificates for the logged-in user.
export async function getCertificates() {
  const response = await fetch(`${API_BASE_URL}/certificates/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  return parseResponse(response);
}

// Generate or resubmit a certificate.
export async function generateCertificate(enrollmentId) {
  const response = await fetch(`${API_BASE_URL}/certificates/generate/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify({
      enrollment_id: enrollmentId,
    }),
  });

  return parseResponse(response);
}

// Approve a generated certificate.
export async function approveCertificate(certificateId) {
  const response = await fetch(
    `${API_BASE_URL}/certificates/${certificateId}/approve/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        approved: true,
      }),
    },
  );

  return parseResponse(response);
}

// Reject a generated certificate with a mandatory reason.
export async function rejectCertificate(certificateId, rejectionReason) {
  if (!rejectionReason?.trim()) {
    throw {
      detail: "Please provide a reason for rejecting this certificate.",
    };
  }

  const response = await fetch(
    `${API_BASE_URL}/certificates/${certificateId}/approve/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        approved: false,
        rejection_reason: rejectionReason.trim(),
      }),
    },
  );

  return parseResponse(response);
}

// View an approved certificate or preview it as an assigned mentor.
export async function viewCertificatePDF(certificateId) {
  const response = await fetch(
    `${API_BASE_URL}/certificates/${certificateId}/pdf/`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  if (!response.ok) {
    const text = await response.text();

    let data = {};

    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { detail: text || "Unable to open certificate." };
    }

    throw data;
  }

  return response.blob();
}

// Download an approved certificate.
export async function downloadCertificatePDF(certificateId) {
  const response = await fetch(
    `${API_BASE_URL}/certificates/${certificateId}/pdf/?download=true`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  if (!response.ok) {
    const text = await response.text();

    let data = {};

    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { detail: text || "Unable to download certificate." };
    }

    throw data;
  }

  return response.blob();
}
