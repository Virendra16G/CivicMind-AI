import type { SchemeDomain } from "../services/schemesApi";

export type RootStackParamList = {
  Welcome: undefined;
  Login: undefined;
  Register: undefined;
  VerifyEmail: { email?: string; token?: string } | undefined;
  ForgotPassword: undefined;
  Dashboard: undefined;
  Assistant: undefined;
  Metasearch: undefined;
  SchemeList: {
    domain: SchemeDomain;
    title: string;
    initialQuery?: string;
  };
  SchemeDetail: {
    slugOrId: string;
    title?: string;
  };
  SavedSchemes: undefined;
  Profile: undefined;
  DomainPreview: {
    id: string;
    title: string;
    marathiTitle: string;
    summary: string;
  };
  Connectivity: undefined;
};
