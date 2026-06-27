/** Report generation API types. */

export interface ReportResponse {
  dataset_id: string;
  html_path: string;
  pdf_path: string;
  file_size_bytes_html: number;
  file_size_bytes_pdf: number;
}
