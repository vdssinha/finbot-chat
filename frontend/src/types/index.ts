export type Role = string;
export type Collection = string;

export interface User {
  username: string;
  role: Role;
  accessible_collections: Collection[];
}

export interface Source {
  source_document: string;
  page_number: number;
  collection: Collection;
  section_title: string;
}

export interface QueryResponse {
  answer: string;
  sources: Source[];
  route: string | null;
  collections_searched: string[] | null;
  guardrail_triggered: boolean;
  guardrail_type: string | null;
  output_warnings: string[];
}

export interface Message {
  id: string;
  type: "user" | "bot";
  content: string;
  response?: QueryResponse;
  timestamp: Date;
}

export interface AdminUser {
  username: string;
  role: Role;
  accessible_collections: Collection[];
}

export interface AdminDocument {
  filename: string;
  directory: string;
  collection: Collection;
  size_kb: number;
}

export interface AdminRole {
  name: string;
  accessible_collections: string[];
}

export interface AdminCollection {
  name: string;
  accessible_by_roles: string[];
}
