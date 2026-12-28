import { useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import HistoryScreen from "@/features/history/components/HistoryScreen";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useAuth from "@/hooks/useAuth";
import { listJobTitleHistory } from "@/services/history/history-service";
import { getJobTitle } from "@/services/job-titles/job-titles-service";

/**
 * Histórico completo do cargo (HIST 12.10; SPEC-012, história 2). O cargo vale para a
 * rede inteira: a permissão com escopo não basta (pesquisa D12).
 */
export default function JobTitleHistoryScreen() {
  const { id: jobTitleId, name } = useLocalSearchParams();
  const roles = useAuth().user?.roles;

  const load = useCallback(
    (query) => listJobTitleHistory(jobTitleId, query, { roles }),
    [jobTitleId, roles],
  );
  const loadHeading = useCallback(async () => {
    const jobTitle = await getJobTitle(jobTitleId, { roles });
    return jobTitle?.name ? `de ${jobTitle.name}` : null;
  }, [jobTitleId, roles]);

  return (
    <HistoryScreen
      backPath={`/job-titles/${jobTitleId}`}
      heading={name ? `de ${name}` : null}
      load={load}
      loadHeading={loadHeading}
      notFoundPath="/job-titles"
      permissionTarget={{}}
      subject={HISTORY_SUBJECTS.JOB_TITLE}
    />
  );
}
