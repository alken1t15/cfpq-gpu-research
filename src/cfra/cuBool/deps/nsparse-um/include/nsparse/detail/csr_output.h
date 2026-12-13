#pragma once

#include <thrust/device_vector.h>
#include <thrust/version.h>
#include <type_traits>
#include <utility>

namespace nsparse {
namespace detail {

// Only for unsigned CSR arrays whose writers construct every element before
// the next reader on the same stream. Thrust 2.3.2 has no public no-init
// constructor. Keep the initialized path on other versions.
template <class Vector>
class csr_output : private Vector {
  using T = typename Vector::value_type;
  static_assert(std::is_unsigned<T>::value, "CSR index must be unsigned");
  const size_t count;

 public:
  explicit csr_output(size_t n, T fallback = T{}) : count(n) {
#if THRUST_VERSION == 200302
    if (n) this->m_storage.allocate(n);
#else
    this->resize(n, fallback);
#endif
  }

  T* storage() {
#if THRUST_VERSION == 200302
    return count ? this->m_storage.data().get() : nullptr;
#else
    return count ? this->data().get() : nullptr;
#endif
  }

  Vector finish() {
#if THRUST_VERSION == 200302
    this->m_size = count;
#endif
    return std::move(static_cast<Vector&>(*this));
  }
};

}  // namespace detail
}  // namespace nsparse
