import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../core/constants/api_constants.dart';
import '../../../core/widgets/mp_button.dart';
import '../../../core/widgets/mp_text_field.dart';
import '../bloc/member_bloc.dart';
import '../bloc/member_event.dart';
import '../bloc/member_state.dart';

/// Member-initiated account closure.
///
/// Required by App Store Review Guideline 5.1.1(v) — an app that lets people
/// create an account must let them start deleting it from inside the app, and
/// deactivation does not count. Google Play's Data deletion policy asks the
/// same. This was missing entirely: the only delete path was admin-side.
///
/// A screen rather than a dialog, deliberately. The consequences run to four
/// lines, there is a password field, and an `AlertDialog` holding all of that is
/// a cramped scroll on a 320dp phone — on the one action in the app that cannot
/// be undone. It reads as the serious thing it is.
///
/// **Not gated on an active plan or a pending payment.** Apple requires
/// deletion to be available, not conditional, and Agreement §21 already says
/// termination does not clear obligations incurred before it. So the forfeit is
/// stated plainly before the member confirms instead of blocking them.
class DeleteAccountScreen extends StatefulWidget {
  const DeleteAccountScreen({super.key});

  @override
  State<DeleteAccountScreen> createState() => _DeleteAccountScreenState();
}

class _DeleteAccountScreenState extends State<DeleteAccountScreen> {
  final _formKey = GlobalKey<FormState>();
  final _passwordCtrl = TextEditingController();
  bool _deleting = false;

  @override
  void dispose() {
    _passwordCtrl.dispose();
    super.dispose();
  }

  Future<void> _confirmAndDelete() async {
    if (_deleting) return;
    if (!_formKey.currentState!.validate()) return;

    final cs = Theme.of(context).colorScheme;
    // A second, explicit confirmation. The password proves identity, not
    // intent — someone can type their own password and still not have meant
    // to end their membership.
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete your account?'),
        content: const Text(
          'This cannot be undone. Your membership ends immediately and any '
          'remaining benefit balance is forfeited.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Keep my account'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: cs.error),
            child: const Text('Delete account'),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) return;
    setState(() => _deleting = true);
    context.read<MemberBloc>().add(
      AccountDeletionRequested(_passwordCtrl.text),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;

    return Scaffold(
      appBar: AppBar(
        backgroundColor: cs.primary,
        foregroundColor: Colors.white,
        title: Text(
          'Delete account',
          style: theme.textTheme.titleLarge!.copyWith(
            color: Colors.white,
            fontWeight: FontWeight.w800,
          ),
        ),
      ),
      body: BlocListener<MemberBloc, MemberState>(
        listenWhen: (_, c) =>
            c is AccountDeleteSuccess || c is AccountDeleteFailure,
        listener: (context, state) {
          if (state is AccountDeleteSuccess) {
            // Deliberately does NOT log out from here. The token is already
            // worthless server-side, but AuthBloc owns the session and the
            // route out; the Account tab listens for this and hands over.
            Navigator.pop(context, true);
          } else if (state is AccountDeleteFailure) {
            setState(() => _deleting = false);
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(state.message),
                behavior: SnackBarBehavior.floating,
                backgroundColor: cs.error,
              ),
            );
          }
        },
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 40),
            child: Form(
              key: _formKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'What happens when you delete',
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const _Consequence(
                    icon: Icons.logout,
                    text:
                        'You are signed out and cannot sign in again with this account.',
                  ),
                  const _Consequence(
                    icon: Icons.pets_outlined,
                    text:
                        'Your pet profiles, photos and vaccination cards are removed.',
                  ),
                  const _Consequence(
                    icon: Icons.health_and_safety_outlined,
                    text:
                        'Your membership ends, and any remaining benefit balance and '
                        'PawPoints are forfeited. Deleting your account is not a '
                        'refund request.',
                  ),
                  const _Consequence(
                    icon: Icons.receipt_long_outlined,
                    text:
                        'Payment and claim records are kept, without your personal '
                        'details, because we are required to keep financial records.',
                  ),
                  const SizedBox(height: 20),
                  // The 90 days is the Privacy Policy's own commitment, quoted
                  // rather than paraphrased so the two cannot drift.
                  Container(
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: cs.surfaceContainerHighest,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Your personal information is deleted or anonymised '
                          'within 90 days, unless we are required by law to keep '
                          'it longer.',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: cs.onSurfaceVariant,
                            height: 1.5,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'See the Privacy Policy, section 5 — Data Retention.',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: cs.onSurfaceVariant,
                            height: 1.5,
                            fontStyle: FontStyle.italic,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Confirm it is you',
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Enter your password to continue.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: cs.onSurfaceVariant,
                    ),
                  ),
                  const SizedBox(height: 12),
                  MpTextField(
                    controller: _passwordCtrl,
                    label: 'Password',
                    obscure: true,
                    autofillHints: const [AutofillHints.password],
                    // Per field, never on the Form — a Form-level
                    // onUserInteraction reddens every field at the first
                    // keystroke anywhere.
                    autovalidateMode: AutovalidateMode.onUserInteraction,
                    validator: (v) => (v ?? '').isEmpty
                        ? 'Enter your password to confirm'
                        : null,
                  ),
                  const SizedBox(height: 24),
                  MpButton(
                    label: 'Delete my account',
                    loading: _deleting,
                    backgroundColor: cs.error,
                    onPressed: _deleting ? null : _confirmAndDelete,
                  ),
                  const SizedBox(height: 12),
                  Center(
                    child: TextButton(
                      onPressed: _deleting
                          ? null
                          : () => Navigator.pop(context, false),
                      child: const Text('Keep my account'),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Need help instead? Contact support at '
                    '${ApiConstants.supportEmail} before deleting — most issues '
                    'can be sorted without closing your account.',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: cs.onSurfaceVariant,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _Consequence extends StatelessWidget {
  final IconData icon;
  final String text;

  const _Consequence({required this.icon, required this.text});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 20, color: cs.onSurfaceVariant),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              text,
              style: theme.textTheme.bodyMedium?.copyWith(height: 1.5),
            ),
          ),
        ],
      ),
    );
  }
}
